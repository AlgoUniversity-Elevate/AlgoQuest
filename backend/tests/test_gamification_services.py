# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import datetime
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connections
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone

from cohorts.models import Cohort
from curriculum.models import Lesson, Module, VideoNote
from gamification.constants import (
    MAX_FREEZE_TOKENS,
    XP_AI_QUIZ_PASS,
    XP_DAILY_QUEST,
    XP_LESSON_COMPLETE,
    XP_STREAK_7D,
    XP_VIDEO_NOTE,
    XP_WEEKLY_QUEST,
)
from gamification.models import (
    LeaderboardSeason,
    QuestContribution,
    QuestDefinition,
    SeasonStanding,
    StreakFreezeLog,
    UserGamification,
    UserQuest,
    XPEvent,
)
from gamification.services import (
    award_ai_quiz_pass_xp,
    award_lesson_completion_xp,
    award_video_note_xp,
    award_xp,
    build_relative_context,
    claim_quest_reward,
    compute_level,
    get_or_create_user_gamification,
    get_quest_period_bounds,
    materialize_quests_for_user,
    record_quest_progress,
    record_streak_activity,
    xp_for_level,
)
from progress.models import UserStreak

User = get_user_model()


def _relative_entries(scores, current_index):
    entries = []
    previous_score = None
    previous_rank = None
    for index, score in enumerate(scores):
        rank = previous_rank if score == previous_score else index + 1
        entries.append({
            'userId': index + 1,
            'name': f'Learner {index + 1}',
            'rank': rank,
            'score': score,
            'isCurrentUser': index == current_index,
        })
        previous_score = score
        previous_rank = rank
    return entries


def _make_user(email="stage2@example.com"):
    return User.objects.create_user(
        username=email,
        email=email,
        password="TestPassword123!",
    )


def _make_cohort(slug="stage2-cohort"):
    return Cohort.objects.create(
        name="Stage 2 Cohort",
        slug=slug,
        description="Test cohort",
        color="from-blue-500 to-indigo-500",
        image="https://example.com/dsa.png",
        duration="8 weeks",
        level="Beginner",
        start_date="2026-01-01",
        price=0,
        original_price=0,
    )


class ComputeLevelTests(TestCase):
    def test_level_boundaries_1_to_10(self):
        expected_thresholds = [
            (1, 0),
            (2, 100),
            (3, 300),
            (4, 600),
            (5, 1000),
            (6, 1500),
            (7, 2100),
            (8, 2800),
            (9, 3600),
            (10, 4500),
        ]
        for level, threshold in expected_thresholds:
            self.assertEqual(xp_for_level(level), threshold)
            info = compute_level(threshold)
            self.assertEqual(info['level'], level)
            self.assertEqual(info['current_level_xp'], threshold)
            self.assertEqual(info['xp_into_level'], 0)
            self.assertEqual(info['progress_percent'], 0.0)
            self.assertTrue(info['title'])

            if level > 1:
                just_before = compute_level(threshold - 1)
                self.assertEqual(just_before['level'], level - 1)
                self.assertEqual(just_before['xp_to_next_level'], 1)

        mid = compute_level(50)
        self.assertEqual(mid['level'], 1)
        self.assertEqual(mid['xp_into_level'], 50)
        self.assertEqual(mid['xp_to_next_level'], 50)
        self.assertEqual(mid['progress_percent'], 50.0)

        negative = compute_level(-50)
        self.assertEqual(negative['level'], 1)
        self.assertEqual(negative['total_xp'], 0)


class RelativeLeaderboardContextTests(TestCase):
    def setUp(self):
        from types import SimpleNamespace

        self.user = SimpleNamespace(id=1, leaderboard_opt_out=False)

    def test_unranked_all_time_users_receive_no_relative_context(self):
        for scores, current_index in [
            ([0, 0, 0], 0),
            ([10, 8, 5, 2, 1], 3),
            ([5, 1, 0], 0),
        ]:
            with self.subTest(scores=scores, current_index=current_index):
                result = build_relative_context(
                    _relative_entries(scores, current_index),
                    self.user,
                )
                self.assertIsNone(result)

    def test_eligible_all_time_user_gets_correct_rank_and_gaps(self):
        result = build_relative_context(
            _relative_entries([20, 18, 16, 14, 12, 10, 8, 6, 5, 4, 3, 2, 1], 10),
            self.user,
        )

        self.assertIsNotNone(result)
        self.assertEqual(result['neighbors'][2]['rank'], 11)
        self.assertEqual(result['neighbors'][2]['score'], 3)
        self.assertEqual(result['pointsToNextRank'], 2)
        self.assertEqual(result['pointsToTop10'], 2)
        self.assertTrue(all(entry['score'] >= 3 for entry in result['neighbors']))

    def test_tied_all_time_scores_keep_shared_rank_and_zero_gap(self):
        result = build_relative_context(
            _relative_entries([10, 10, 8, 6, 4, 2, 1], 1),
            self.user,
        )

        self.assertIsNotNone(result)
        self.assertEqual([entry['rank'] for entry in result['neighbors'][:2]], [1, 1])
        self.assertEqual(result['pointsToNextRank'], 0)
        self.assertEqual(result['pointsToTop10'], 0)

    def test_seasonal_context_uses_positive_season_xp_only(self):
        result = build_relative_context(
            _relative_entries([20, 10, 0], 1),
            self.user,
            scope='season',
        )

        self.assertIsNotNone(result)
        self.assertEqual([entry['score'] for entry in result['neighbors']], [20, 10])
        self.assertEqual(result['pointsToNextRank'], 11)
        self.assertEqual(result['pointsToTop10'], 0)
        self.assertIsNone(build_relative_context(
            _relative_entries([20, 10, 0], 2),
            self.user,
            scope='season',
        ))

    def test_opted_out_user_receives_no_relative_context(self):
        self.user.leaderboard_opt_out = True
        result = build_relative_context(
            _relative_entries([10, 8, 5, 3, 1], 2),
            self.user,
        )
        self.assertIsNone(result)


class AwardXPAndSeasonTests(TestCase):
    def setUp(self):
        self.user = _make_user()
        self.cohort = _make_cohort()
        self.module = Module.objects.create(
            cohort=self.cohort, title="M1", order=1, is_published=True
        )
        self.lesson = Lesson.objects.create(
            module=self.module, title="L1", order=1, lesson_type="video", is_published=True
        )

    def test_duplicate_xp_awards_are_idempotent(self):
        first = award_lesson_completion_xp(self.user, self.lesson)
        second = award_lesson_completion_xp(self.user, self.lesson)

        self.assertTrue(first['awarded'])
        self.assertEqual(first['xp_awarded'], XP_LESSON_COMPLETE)
        self.assertFalse(second['awarded'])
        self.assertEqual(second['xp_awarded'], 0)

        gam = UserGamification.objects.get(user=self.user)
        self.assertEqual(gam.total_xp, XP_LESSON_COMPLETE)
        self.assertEqual(gam.level, 1)
        self.assertEqual(XPEvent.objects.filter(user=self.user).count(), 1)

    def test_unrelated_xp_event_integrity_errors_are_raised(self):
        with patch.object(
            XPEvent.objects,
            'create',
            side_effect=IntegrityError('unexpected constraint failure'),
        ):
            with self.assertRaises(IntegrityError):
                award_xp(
                    user=self.user,
                    source_type=XPEvent.SOURCE_LESSON_COMPLETE,
                    amount=XP_LESSON_COMPLETE,
                    idempotency_key='lesson_complete:unexpected',
                )

        self.assertFalse(UserGamification.objects.filter(user=self.user).exists())
        self.assertFalse(XPEvent.objects.filter(user=self.user).exists())

    def test_ai_quiz_pass_threshold_and_idempotency(self):
        # 59% must fail (no rounding up)
        res_59 = award_ai_quiz_pass_xp(self.user, self.lesson, score=59, total_questions=100)
        self.assertFalse(res_59['awarded'])
        self.assertEqual(res_59['xp_awarded'], 0)

        # Invalid scores, booleans, and zero/negative totals must raise ValueError
        for bad_score, bad_total in [
            (1, 0),
            (1, -5),
            (-1, 5),
            (6, 5),
            (True, 5),
            (3, True),
            ("3", 5),
            (3, "5"),
        ]:
            with self.assertRaises(ValueError):
                award_ai_quiz_pass_xp(self.user, self.lesson, score=bad_score, total_questions=bad_total)

        # Exactly 60% passes
        pass_res = award_ai_quiz_pass_xp(self.user, self.lesson, score=3, total_questions=5)
        self.assertTrue(pass_res['awarded'])
        self.assertEqual(pass_res['xp_awarded'], XP_AI_QUIZ_PASS)

        # Repeating above 60% does not award duplicate XP
        repeat_res = award_ai_quiz_pass_xp(self.user, self.lesson, score=5, total_questions=5)
        self.assertFalse(repeat_res['awarded'])
        self.assertEqual(UserGamification.objects.get(user=self.user).total_xp, XP_AI_QUIZ_PASS)

    def test_level_recalculation_across_awards(self):
        res = award_xp(
            user=self.user,
            source_type=XPEvent.SOURCE_WEEKLY_QUEST,
            amount=320,
            idempotency_key="test:levelup",
        )
        self.assertTrue(res['awarded'])
        self.assertTrue(res['leveled_up'])
        self.assertEqual(res['level'], 3)
        self.assertEqual(res['total_xp'], 320)

        gam = UserGamification.objects.get(user=self.user)
        self.assertEqual(gam.level, 3)
        self.assertEqual(gam.total_xp, 320)

    def test_seasonal_xp_only_updates_during_active_season_window(self):
        now = timezone.now()
        past_season = LeaderboardSeason.objects.create(
            slug="past-season",
            name="Past",
            starts_at=now - timedelta(days=20),
            ends_at=now - timedelta(days=1),
            is_active=True,
        )
        active_season = LeaderboardSeason.objects.create(
            slug="active-season",
            name="Active",
            starts_at=now - timedelta(hours=1),
            ends_at=now + timedelta(days=10),
            is_active=True,
        )
        inactive_season = LeaderboardSeason.objects.create(
            slug="inactive-season",
            name="Inactive",
            starts_at=now - timedelta(hours=1),
            ends_at=now + timedelta(days=10),
            is_active=False,
        )
        future_season = LeaderboardSeason.objects.create(
            slug="future-season",
            name="Future",
            starts_at=now + timedelta(days=1),
            ends_at=now + timedelta(days=10),
            is_active=True,
        )

        # Boundary: exact starts_at is included, exact ends_at is excluded
        award_xp(
            user=self.user,
            source_type=XPEvent.SOURCE_LESSON_COMPLETE,
            amount=XP_LESSON_COMPLETE,
            idempotency_key="season:in-window",
            cohort=self.cohort,
            awarded_at=active_season.starts_at,
        )
        award_xp(
            user=self.user,
            source_type=XPEvent.SOURCE_LESSON_COMPLETE,
            amount=XP_LESSON_COMPLETE,
            idempotency_key="season:at-end",
            cohort=self.cohort,
            awarded_at=active_season.ends_at,
        )

        # All-time XP gets both awards (50 XP), active season only gets the in-window award (25 XP)
        self.assertEqual(UserGamification.objects.get(user=self.user).total_xp, 50)
        self.assertEqual(
            SeasonStanding.objects.get(season=active_season, cohort=None, user=self.user).xp,
            25,
        )
        self.assertEqual(
            SeasonStanding.objects.get(season=active_season, cohort=self.cohort, user=self.user).xp,
            25,
        )
        self.assertFalse(SeasonStanding.objects.filter(season=past_season).exists())
        self.assertFalse(SeasonStanding.objects.filter(season=inactive_season).exists())
        self.assertFalse(SeasonStanding.objects.filter(season=future_season).exists())

    def test_race_safe_first_time_gamification_creation_recovery(self):
        # Simulate another worker inserting UserGamification between DoesNotExist and create()
        UserGamification.objects.create(user=self.user, total_xp=10)
        original_get = UserGamification.objects.get
        call_count = {'n': 0}

        def miss_once_then_get(*args, **kwargs):
            call_count['n'] += 1
            if call_count['n'] == 1:
                raise UserGamification.DoesNotExist
            return original_get(*args, **kwargs)

        with patch.object(UserGamification.objects, 'get', side_effect=miss_once_then_get):
            gam = get_or_create_user_gamification(self.user)
            self.assertEqual(gam.user_id, self.user.id)
            self.assertEqual(gam.total_xp, 10)

        other = _make_user("race2@example.com")
        UserGamification.objects.create(user=other, total_xp=0)
        orig_qs_get = UserGamification.objects.select_for_update().get
        lock_calls = {'n': 0}

        with patch('gamification.services._lock_user_gamification') as mock_lock:
            # Verify IntegrityError recovery inside _lock_user_gamification directly
            mock_lock.side_effect = None
        from gamification.services import _lock_user_gamification
        from django.db import transaction

        with patch.object(
            UserGamification.objects,
            'select_for_update',
        ) as mock_sfu:
            def sfu_side_effect():
                lock_calls['n'] += 1
                if lock_calls['n'] == 1:
                    class MissOnce:
                        def get(self, **kw):
                            raise UserGamification.DoesNotExist
                    return MissOnce()
                return UserGamification.objects.filter()
            mock_sfu.side_effect = sfu_side_effect
            with transaction.atomic():
                locked = _lock_user_gamification(other)
                self.assertEqual(locked.user_id, other.id)
                self.assertEqual(UserGamification.objects.filter(user=other).count(), 1)


class ConcurrentGamificationCreationTests(TransactionTestCase):
    def test_simultaneous_first_time_xp_awards_are_safe(self):
        user = _make_user("concurrent@example.com")

        def worker(idx):
            connections.close_all()
            return award_xp(
                user=user,
                source_type=XPEvent.SOURCE_LESSON_COMPLETE,
                amount=25,
                idempotency_key=f"concurrent:{idx}",
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(worker, [1, 2]))

        connections.close_all()
        self.assertEqual(sum(1 for r in results if r['awarded']), 2)
        gam = UserGamification.objects.get(user=user)
        self.assertEqual(gam.total_xp, 50)
        self.assertEqual(UserGamification.objects.filter(user=user).count(), 1)


class StreakAndFreezeTests(TestCase):
    def setUp(self):
        self.user = _make_user("streak@example.com")

    @override_settings(TIME_ZONE='Asia/Kolkata')
    def test_uses_timezone_localdate(self):
        # 2026-12-17 18:29 UTC == 2026-12-17 23:59 IST
        ist_before_midnight = datetime.datetime(2026, 12, 17, 18, 29, tzinfo=datetime.timezone.utc)
        # 2026-12-17 18:31 UTC == 2026-12-18 00:01 IST
        ist_after_midnight = datetime.datetime(2026, 12, 17, 18, 31, tzinfo=datetime.timezone.utc)

        with patch('django.utils.timezone.now', return_value=ist_before_midnight):
            res1 = record_streak_activity(self.user)
        with patch('django.utils.timezone.now', return_value=ist_after_midnight):
            res2 = record_streak_activity(self.user)

        self.assertEqual(res1['last_active_date'], datetime.date(2026, 12, 17))
        self.assertEqual(res2['last_active_date'], datetime.date(2026, 12, 18))
        self.assertEqual(res2['current_streak'], 2)
        self.assertEqual(res2['total_active_days'], 2)

    def test_freeze_consumption_preserves_streak_without_counting_frozen_day_active(self):
        UserGamification.objects.create(user=self.user, freeze_tokens=1)
        day1 = datetime.date(2026, 12, 1)
        day3 = datetime.date(2026, 12, 3)  # Missed 2026-12-02 (gap == 2)

        record_streak_activity(self.user, activity_date=day1)
        res = record_streak_activity(self.user, activity_date=day3)

        self.assertTrue(res['freeze_used'])
        self.assertEqual(res['frozen_date'], datetime.date(2026, 12, 2))
        self.assertEqual(res['current_streak'], 2)
        self.assertEqual(res['total_active_days'], 2)  # Only day1 and day3, NOT day2
        self.assertEqual(res['freeze_tokens'], 0)
        self.assertEqual(StreakFreezeLog.objects.filter(user=self.user).count(), 1)

        # Missing 1 day with 0 freeze tokens breaks streak
        day5 = datetime.date(2026, 12, 5)
        res_broken = record_streak_activity(self.user, activity_date=day5)
        self.assertFalse(res_broken['freeze_used'])
        self.assertEqual(res_broken['current_streak'], 1)
        self.assertEqual(res_broken['total_active_days'], 3)

    def test_seven_day_milestone_reward_no_duplicates_and_freeze_cap(self):
        start = datetime.date(2026, 12, 1)
        for offset in range(7):
            res = record_streak_activity(self.user, activity_date=start + timedelta(days=offset))

        self.assertEqual(res['current_streak'], 7)
        self.assertEqual(res['milestone_xp_awarded'], XP_STREAK_7D)
        self.assertEqual(res['freeze_tokens_granted'], 1)
        self.assertEqual(res['freeze_tokens'], 1)

        # Calling again on the same day awards nothing extra
        same_day = record_streak_activity(self.user, activity_date=start + timedelta(days=6))
        self.assertEqual(same_day['milestone_xp_awarded'], 0)
        self.assertEqual(same_day['freeze_tokens_granted'], 0)

        # Reach day 14 -> +50 XP and +1 freeze token (now 2/2)
        for offset in range(7, 14):
            res14 = record_streak_activity(self.user, activity_date=start + timedelta(days=offset))
        self.assertEqual(res14['current_streak'], 14)
        self.assertEqual(res14['milestone_xp_awarded'], XP_STREAK_7D)
        self.assertEqual(res14['freeze_tokens_granted'], 1)
        self.assertEqual(res14['freeze_tokens'], MAX_FREEZE_TOKENS)

        # Reach day 21 -> +50 XP, freeze tokens capped at 2
        for offset in range(14, 21):
            res21 = record_streak_activity(self.user, activity_date=start + timedelta(days=offset))
        self.assertEqual(res21['current_streak'], 21)
        self.assertEqual(res21['milestone_xp_awarded'], XP_STREAK_7D)
        self.assertEqual(res21['freeze_tokens_granted'], 0)
        self.assertEqual(res21['freeze_tokens'], MAX_FREEZE_TOKENS)
        self.assertEqual(UserGamification.objects.get(user=self.user).total_xp, XP_STREAK_7D * 3)


class QuestServicesTests(TestCase):
    def setUp(self):
        self.user = _make_user("quest@example.com")
        self.daily_quest = QuestDefinition.objects.create(
            slug="daily-1-lesson",
            title="Complete 1 lesson today",
            period=QuestDefinition.PERIOD_DAILY,
            metric=QuestDefinition.METRIC_LESSONS_COMPLETED,
            target_value=1,
            xp_reward=XP_DAILY_QUEST,
        )
        self.weekly_quest = QuestDefinition.objects.create(
            slug="weekly-2-lessons",
            title="Complete 2 lessons this week",
            period=QuestDefinition.PERIOD_WEEKLY,
            metric=QuestDefinition.METRIC_LESSONS_COMPLETED,
            target_value=2,
            xp_reward=XP_WEEKLY_QUEST,
            freeze_token_reward=1,
        )

    def test_materialize_bounds_and_duplicate_contributions_blocked(self):
        # Friday 2026-12-18 -> weekly bounds Mon 2026-12-14 .. Sun 2026-12-20
        friday = datetime.date(2026, 12, 18)
        d_bounds = get_quest_period_bounds(QuestDefinition.PERIOD_DAILY, friday)
        w_bounds = get_quest_period_bounds(QuestDefinition.PERIOD_WEEKLY, friday)
        self.assertEqual(d_bounds, (friday, friday))
        self.assertEqual(w_bounds, (datetime.date(2026, 12, 14), datetime.date(2026, 12, 20)))

        # Materializing twice is safe and returns the same rows
        first_mat = materialize_quests_for_user(self.user, target_date=friday)
        second_mat = materialize_quests_for_user(self.user, target_date=friday)
        self.assertEqual([q.id for q in first_mat], [q.id for q in second_mat])

        # Same lesson contribution twice only counts once
        record_quest_progress(
            self.user, QuestDefinition.METRIC_LESSONS_COMPLETED, "lesson:101", target_date=friday
        )
        record_quest_progress(
            self.user, QuestDefinition.METRIC_LESSONS_COMPLETED, "lesson:101", target_date=friday
        )

        daily_uq = UserQuest.objects.get(user=self.user, quest=self.daily_quest, period_start=friday)
        weekly_uq = UserQuest.objects.get(user=self.user, quest=self.weekly_quest, period_start=w_bounds[0])
        self.assertEqual(daily_uq.progress_value, 1)
        self.assertIsNotNone(daily_uq.completed_at)
        self.assertEqual(weekly_uq.progress_value, 1)
        self.assertIsNone(weekly_uq.completed_at)
        self.assertEqual(QuestContribution.objects.filter(user_quest=weekly_uq).count(), 1)

    def test_atomic_idempotent_quest_claims(self):
        friday = datetime.date(2026, 12, 18)
        record_quest_progress(
            self.user, QuestDefinition.METRIC_LESSONS_COMPLETED, "lesson:101", target_date=friday
        )
        daily_uq = UserQuest.objects.get(user=self.user, quest=self.daily_quest, period_start=friday)
        weekly_uq = UserQuest.objects.get(user=self.user, quest=self.weekly_quest)

        # Incomplete weekly quest cannot be claimed
        with self.assertRaises(ValidationError):
            claim_quest_reward(self.user, weekly_uq.id)

        # Claiming daily quest awards 25 XP once
        claim1 = claim_quest_reward(self.user, daily_uq.id)
        claim2 = claim_quest_reward(self.user, daily_uq.id)
        self.assertTrue(claim1['claimed'])
        self.assertFalse(claim1['already_claimed'])
        self.assertEqual(claim1['xp_awarded'], XP_DAILY_QUEST)
        self.assertFalse(claim2['claimed'])
        self.assertTrue(claim2['already_claimed'])
        self.assertEqual(claim2['xp_awarded'], 0)

        # Complete weekly quest -> claim awards 100 XP + 1 freeze token
        record_quest_progress(
            self.user, QuestDefinition.METRIC_LESSONS_COMPLETED, "lesson:102", target_date=friday
        )
        w_claim = claim_quest_reward(self.user, weekly_uq.id)
        self.assertTrue(w_claim['claimed'])
        self.assertEqual(w_claim['xp_awarded'], XP_WEEKLY_QUEST)
        self.assertEqual(w_claim['freeze_tokens_granted'], 1)

        gam = UserGamification.objects.get(user=self.user)
        self.assertEqual(gam.total_xp, XP_DAILY_QUEST + XP_WEEKLY_QUEST)
        self.assertEqual(gam.freeze_tokens, 1)


class VideoNoteRewardHelperTests(TestCase):
    def setUp(self):
        self.user = _make_user("notes@example.com")
        self.cohort = _make_cohort("notes-cohort")
        self.module = Module.objects.create(
            cohort=self.cohort, title="M1", order=1, is_published=True
        )
        self.lesson = Lesson.objects.create(
            module=self.module, title="L1", order=1, lesson_type="video", is_published=True
        )

    def test_daily_note_limit_and_delete_recreate_protection(self):
        day = datetime.date(2026, 12, 18)

        n1 = VideoNote.objects.create(
            user=self.user, lesson=self.lesson, cohort=self.cohort, content="Note 1", timestamp=10.0
        )
        r1 = award_video_note_xp(self.user, note=n1, activity_date=day)
        self.assertTrue(r1['awarded'])
        self.assertEqual(r1['xp_awarded'], XP_VIDEO_NOTE)

        # Retrying same note does not consume another slot
        r1_dup = award_video_note_xp(self.user, note=n1, activity_date=day)
        self.assertFalse(r1_dup['awarded'])

        # Delete note 1 and create notes 2, 3, 4 on the same day
        n1.delete()
        n2 = VideoNote.objects.create(
            user=self.user, lesson=self.lesson, cohort=self.cohort, content="Note 2", timestamp=20.0
        )
        n3 = VideoNote.objects.create(
            user=self.user, lesson=self.lesson, cohort=self.cohort, content="Note 3", timestamp=30.0
        )
        n4 = VideoNote.objects.create(
            user=self.user, lesson=self.lesson, cohort=self.cohort, content="Note 4", timestamp=40.0
        )

        r2 = award_video_note_xp(self.user, note=n2, activity_date=day)
        n2.delete()
        r3 = award_video_note_xp(self.user, note=n3, activity_date=day)
        n3.delete()
        r4 = award_video_note_xp(self.user, note=n4, activity_date=day)

        self.assertTrue(r2['awarded'])
        self.assertTrue(r3['awarded'])
        self.assertFalse(r4['awarded'])
        self.assertEqual(r4['xp_awarded'], 0)
        self.assertEqual(UserGamification.objects.get(user=self.user).total_xp, XP_VIDEO_NOTE * 3)

        # Next local day resets daily allowance
        next_day = day + timedelta(days=1)
        n5 = VideoNote.objects.create(
            user=self.user, lesson=self.lesson, cohort=self.cohort, content="Note 5", timestamp=50.0
        )
        r5 = award_video_note_xp(self.user, note=n5, activity_date=next_day)
        self.assertTrue(r5['awarded'])
        self.assertEqual(UserGamification.objects.get(user=self.user).total_xp, XP_VIDEO_NOTE * 4)
