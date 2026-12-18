# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from cohorts.models import Cohort
from ctf.models import CTFEvent, Challenge, Solve, Team, TeamMember
from curriculum.models import GeneratedQuizQuestion, Lesson, Module, VideoNote
from enrollments.models import Enrollment
from gamification.constants import (
    XP_AI_QUIZ_PASS,
    XP_DAILY_QUEST,
    XP_LESSON_COMPLETE,
    XP_VIDEO_NOTE,
    XP_WEEKLY_QUEST,
)
from gamification.models import (
    LeaderboardSeason,
    QuestDefinition,
    SeasonStanding,
    UserGamification,
    UserQuest,
    XPEvent,
)

User = get_user_model()


def _make_user(email, first_name=""):
    return User.objects.create_user(
        username=email,
        email=email,
        password="TestPassword123!",
        first_name=first_name,
    )


def _make_cohort(slug="gam-api-cohort"):
    return Cohort.objects.create(
        name="Gamification Cohort",
        slug=slug,
        description="Cohort for gamification API tests",
        color="from-blue-500 to-purple-500",
        image="https://example.com/cohort.png",
        duration="8 weeks",
        level="Intermediate",
        start_date="2026-01-01",
        price=0,
        original_price=0,
        is_active=True,
    )


class GamificationAPIIntegrationTests(APITestCase):
    def setUp(self):
        self.cohort = _make_cohort()
        self.module = Module.objects.create(
            cohort=self.cohort, title="Module 1", order=1, is_published=True
        )
        self.lesson1 = Lesson.objects.create(
            module=self.module, title="Lesson 1", order=1, lesson_type="video", is_published=True
        )
        self.lesson2 = Lesson.objects.create(
            module=self.module, title="Lesson 2", order=2, lesson_type="mcq", is_published=True
        )
        self.user = _make_user("alice@example.com", "Alice")
        self.other = _make_user("bob@example.com", "Bob")
        Enrollment.objects.create(user=self.user, cohort=self.cohort, amount=0, status="active")
        Enrollment.objects.create(user=self.other, cohort=self.cohort, amount=0, status="active")

        now = timezone.now()
        self.season = LeaderboardSeason.objects.create(
            slug="winter-2026",
            name="Winter 2026",
            starts_at=now - timedelta(days=2),
            ends_at=now + timedelta(days=20),
            is_active=True,
        )
        self.daily_quest = QuestDefinition.objects.create(
            slug="daily-lesson",
            title="Complete 1 lesson",
            period=QuestDefinition.PERIOD_DAILY,
            metric=QuestDefinition.METRIC_LESSONS_COMPLETED,
            target_value=1,
            xp_reward=XP_DAILY_QUEST,
        )
        self.weekly_quest = QuestDefinition.objects.create(
            slug="weekly-quiz",
            title="Pass 1 AI quiz",
            period=QuestDefinition.PERIOD_WEEKLY,
            metric=QuestDefinition.METRIC_AI_QUIZZES_PASSED,
            target_value=1,
            xp_reward=XP_WEEKLY_QUEST,
        )

    def test_lesson_completion_awards_xp_once_and_updates_quests_and_profile(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("lesson-complete", args=[self.lesson1.id])

        r1 = self.client.patch(url, {"completed": True}, format="json")
        self.assertEqual(r1.status_code, status.HTTP_200_OK)
        self.assertEqual(r1.data["xpAwarded"], XP_LESSON_COMPLETE)
        self.assertEqual(r1.data["totalXp"], XP_LESSON_COMPLETE)
        self.assertEqual(r1.data["streakDay"], 1)

        # Uncomplete then re-complete must NOT award duplicate XP
        self.client.patch(url, {"completed": False}, format="json")
        r2 = self.client.patch(url, {"completed": True}, format="json")
        self.assertEqual(r2.status_code, status.HTTP_200_OK)
        self.assertEqual(r2.data["xpAwarded"], 0)
        self.assertEqual(r2.data["totalXp"], XP_LESSON_COMPLETE)

        # Profile reflects XP, level, freezes, and recentXpEvents
        prof = self.client.get(reverse("profile"))
        self.assertEqual(prof.status_code, status.HTTP_200_OK)
        self.assertEqual(prof.data["gamification"]["totalXp"], XP_LESSON_COMPLETE)
        self.assertEqual(prof.data["gamification"]["level"], 1)
        self.assertEqual(prof.data["gamification"]["freezeTokens"], 0)
        self.assertEqual(len(prof.data["recentXpEvents"]), 1)

        # Daily quest is now completed and claimable
        quests_res = self.client.get(reverse("gamification-quests"))
        self.assertEqual(quests_res.status_code, status.HTTP_200_OK)
        daily = quests_res.data["daily"][0]
        self.assertTrue(daily["isCompleted"])
        self.assertTrue(daily["canClaim"])

    def test_video_note_api_daily_cap_and_delete_protection(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("lesson-notes", args=[self.cohort.slug, self.lesson1.id])

        note_ids = []
        for idx in range(3):
            res = self.client.post(url, {"content": f"Note {idx}", "timestamp": idx * 10}, format="json")
            self.assertEqual(res.status_code, status.HTTP_201_CREATED)
            self.assertEqual(res.data["xpAwarded"], XP_VIDEO_NOTE)
            note_ids.append(res.data["note"]["id"])

        # Delete a note and create a 4th note on the same day -> 0 XP
        del_url = reverse("delete-lesson-note", args=[self.cohort.slug, self.lesson1.id, note_ids[0]])
        self.client.delete(del_url)
        res4 = self.client.post(url, {"content": "Note 4", "timestamp": 50}, format="json")
        self.assertEqual(res4.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res4.data["xpAwarded"], 0)
        self.assertEqual(UserGamification.objects.get(user=self.user).total_xp, XP_VIDEO_NOTE * 3)

    def test_ai_quiz_evaluate_api_threshold_dedupe_and_client_mcq_isolation(self):
        self.client.force_authenticate(user=self.user)

        # Client-trusted submit_mcq must NEVER award XP
        mcq_res = self.client.post(
            reverse("lesson-mcq-submit", args=[self.lesson2.id]),
            {"score": 100, "total": 100},
            format="json",
        )
        self.assertEqual(mcq_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(XPEvent.objects.filter(user=self.user).count(), 0)

        # Create 5 server-side AI quiz questions
        questions = [
            GeneratedQuizQuestion.objects.create(
                user=self.user,
                lesson=self.lesson1,
                question=f"Q{i}",
                question_type="mcq",
                options=["A", "B", "C", "D"],
                correct_answer=0,
                order=i,
            )
            for i in range(5)
        ]

        eval_url = reverse("evaluate-quiz", args=[self.lesson1.id])

        # 2/5 = 40% (below 60%) -> fails, 0 XP
        fail_answers = [{"question_id": q.id, "selected_index": 0 if i < 2 else 1} for i, q in enumerate(questions)]
        r_fail = self.client.post(eval_url, {"answers": fail_answers}, format="json")
        self.assertEqual(r_fail.status_code, status.HTTP_200_OK)
        self.assertFalse(r_fail.data["passed"])
        self.assertEqual(r_fail.data["xpAwarded"], 0)

        # Duplicate question_id in answers cannot inflate score above 2/5
        dup_answers = [
            {"question_id": questions[0].id, "selected_index": 0},
            {"question_id": questions[0].id, "selected_index": 0},
            {"question_id": questions[0].id, "selected_index": 0},
        ]
        r_dup = self.client.post(eval_url, {"answers": dup_answers}, format="json")
        self.assertEqual(r_dup.data["score"], 1)
        self.assertFalse(r_dup.data["passed"])
        self.assertEqual(r_dup.data["xpAwarded"], 0)

        # 3/5 = 60% -> passes, awards 30 XP once
        pass_answers = [{"question_id": q.id, "selected_index": 0 if i < 3 else 1} for i, q in enumerate(questions)]
        r_pass = self.client.post(eval_url, {"answers": pass_answers}, format="json")
        self.assertEqual(r_pass.status_code, status.HTTP_200_OK)
        self.assertTrue(r_pass.data["passed"])
        self.assertEqual(r_pass.data["xpAwarded"], XP_AI_QUIZ_PASS)

        # Retake 5/5 -> still 0 extra XP
        r_retake = self.client.post(
            eval_url,
            {"answers": [{"question_id": q.id, "selected_index": 0} for q in questions]},
            format="json",
        )
        self.assertEqual(r_retake.data["xpAwarded"], 0)
        self.assertEqual(UserGamification.objects.get(user=self.user).total_xp, XP_AI_QUIZ_PASS)

    def test_quest_claim_auth_ownership_and_double_claim_protection(self):
        # Unauthenticated rejected
        unauth = self.client.get(reverse("gamification-quests"))
        self.assertEqual(unauth.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.user)
        # Complete lesson 1 so daily_quest is ready, weekly_quest is incomplete
        self.client.patch(reverse("lesson-complete", args=[self.lesson1.id]), {"completed": True}, format="json")
        quests_res = self.client.get(reverse("gamification-quests"))
        daily_id = quests_res.data["daily"][0]["id"]
        weekly_id = quests_res.data["weekly"][0]["id"]

        # Incomplete quest cannot be claimed
        r_inc = self.client.post(reverse("gamification-quest-claim", args=[weekly_id]))
        self.assertEqual(r_inc.status_code, status.HTTP_400_BAD_REQUEST)

        # Another user cannot claim user's quest
        other_client = self.client_class()
        other_client.force_authenticate(user=self.other)
        r_other = other_client.post(reverse("gamification-quest-claim", args=[daily_id]))
        self.assertEqual(r_other.status_code, status.HTTP_404_NOT_FOUND)

        # First claim succeeds, second returns 409
        r_claim1 = self.client.post(reverse("gamification-quest-claim", args=[daily_id]))
        self.assertEqual(r_claim1.status_code, status.HTTP_200_OK)
        self.assertEqual(r_claim1.data["xpAwarded"], XP_DAILY_QUEST)

        r_claim2 = self.client.post(reverse("gamification-quest-claim", args=[daily_id]))
        self.assertEqual(r_claim2.status_code, status.HTTP_409_CONFLICT)

        # Summary & XP history reflect awards
        summary = self.client.get(reverse("gamification-summary"))
        self.assertEqual(summary.status_code, status.HTTP_200_OK)
        self.assertEqual(summary.data["gamification"]["totalXp"], XP_LESSON_COMPLETE + XP_DAILY_QUEST)

        history = self.client.get(reverse("gamification-xp-history"))
        self.assertEqual(history.status_code, status.HTTP_200_OK)
        self.assertEqual(history.data["totalCount"], 2)

    def test_empty_gamification_configuration_returns_empty_payloads(self):
        self.daily_quest.is_active = False
        self.daily_quest.save(update_fields=["is_active"])
        self.weekly_quest.is_active = False
        self.weekly_quest.save(update_fields=["is_active"])
        self.season.is_active = False
        self.season.save(update_fields=["is_active"])
        self.client.force_authenticate(user=self.user)

        quests = self.client.get(reverse("gamification-quests"))
        self.assertEqual(quests.status_code, status.HTTP_200_OK)
        self.assertEqual(quests.data["daily"], [])
        self.assertEqual(quests.data["weekly"], [])

        summary = self.client.get(reverse("gamification-summary"))
        self.assertEqual(summary.status_code, status.HTTP_200_OK)
        self.assertEqual(summary.data["questsSummary"]["dailyTotal"], 0)
        self.assertEqual(summary.data["questsSummary"]["weeklyTotal"], 0)

        global_board = self.client.get(reverse("gamification-leaderboard"))
        self.assertEqual(global_board.status_code, status.HTTP_200_OK)
        self.assertIsNone(global_board.data["activeSeason"])
        self.assertEqual(global_board.data["podium"], [])
        self.assertEqual(global_board.data["entries"], [])

        cohort_board = self.client.get(
            reverse("cohort-leaderboard", args=[self.cohort.slug]),
            {"scope": "season"},
        )
        self.assertEqual(cohort_board.status_code, status.HTTP_200_OK)
        self.assertIsNone(cohort_board.data["activeSeason"])
        self.assertEqual(cohort_board.data["podium"], [])

    def test_seasonal_leaderboard_relative_context_and_opt_out_privacy(self):
        # User completes lesson 1 (25 XP in active season) and claims daily quest (25 XP global season only)
        self.client.force_authenticate(user=self.user)
        self.client.patch(reverse("lesson-complete", args=[self.lesson1.id]), {"completed": True}, format="json")

        # Other completes lesson 1 & lesson 2 (50 XP in cohort season)
        other_client = self.client_class()
        other_client.force_authenticate(user=self.other)
        other_client.patch(reverse("lesson-complete", args=[self.lesson1.id]), {"completed": True}, format="json")
        other_client.patch(reverse("lesson-complete", args=[self.lesson2.id]), {"completed": True}, format="json")

        # 1. Seasonal cohort leaderboard ranks Other (#1, 50 XP) > User (#2, 25 XP)
        lb_season = self.client.get(
            reverse("cohort-leaderboard", args=[self.cohort.slug]),
            {"scope": "season"},
        )
        self.assertEqual(lb_season.status_code, status.HTTP_200_OK)
        self.assertEqual(lb_season.data["scope"], "season")
        self.assertEqual(lb_season.data["totalMembers"], 2)
        self.assertEqual(lb_season.data["podium"][0]["userId"], self.other.id)
        self.assertEqual(lb_season.data["podium"][0]["score"], 50)
        self.assertEqual(lb_season.data["currentUserEntry"]["rank"], 2)
        self.assertEqual(lb_season.data["currentUserEntry"]["score"], 25)
        self.assertEqual(lb_season.data["relativeContext"]["pointsToNextRank"], 26)
        self.assertEqual(len(lb_season.data["relativeContext"]["neighbors"]), 2)
        self.assertNotIn("@", str(lb_season.data))

        # 2. All-time cohort leaderboard preserves legacy scoring formula
        lb_all = self.client.get(reverse("cohort-leaderboard", args=[self.cohort.slug]))
        self.assertEqual(lb_all.data["scope"], "all_time")
        self.assertEqual(lb_all.data["currentUserEntry"]["score"], 10 + 3 + 1)  # 1 lesson*10 + streak 1*3 + active 1*1

        # 3. Global seasonal leaderboard works
        global_lb = self.client.get(reverse("gamification-leaderboard"))
        self.assertEqual(global_lb.status_code, status.HTTP_200_OK)
        self.assertEqual(global_lb.data["totalMembers"], 2)

        # 4. Opt-out via PATCH /api/profile (rejects invalid types)
        bad_patch = self.client.patch(reverse("profile"), {"leaderboardOptOut": "yes"}, format="json")
        self.assertEqual(bad_patch.status_code, status.HTTP_400_BAD_REQUEST)

        patch_res = self.client.patch(reverse("profile"), {"leaderboardOptOut": True}, format="json")
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertTrue(patch_res.data["user"]["leaderboardOptOut"])

        # Opted-out user is excluded from cohort (all_time & season) and global leaderboards
        lb_after_opt_out = other_client.get(
            reverse("cohort-leaderboard", args=[self.cohort.slug]),
            {"scope": "season"},
        )
        self.assertEqual(lb_after_opt_out.data["totalMembers"], 1)
        self.assertEqual([e["userId"] for e in lb_after_opt_out.data["podium"]], [self.other.id])

        self_lb = self.client.get(reverse("cohort-leaderboard", args=[self.cohort.slug]))
        self.assertTrue(self_lb.data["optedOut"])
        self.assertIsNone(self_lb.data["currentUserEntry"])
        self.assertIsNone(self_lb.data["relativeContext"])

        self_global = self.client.get(reverse("gamification-leaderboard"))
        self.assertTrue(self_global.data["optedOut"])
        self.assertEqual(self_global.data["totalMembers"], 1)
        self.assertIsNone(self_global.data["currentUserEntry"])

    def test_ctf_global_leaderboard_respects_opt_out_and_keeps_scoring_separate(self):
        event = CTFEvent.objects.create(
            slug="practice-opt",
            title="Practice",
            kind=CTFEvent.KIND_PRACTICE,
            is_published=True,
        )
        ch = Challenge.objects.create(
            event=event, title="Ch1", description="desc", points=200, is_published=True
        )
        team = Team.objects.create(event=event, name="SoloAlice", captain=self.user, is_solo=True)
        TeamMember.objects.create(team=team, event=event, user=self.user)
        Solve.objects.create(challenge=ch, team=team, user=self.user)

        # CTF solve must NOT award LMS XP
        self.assertEqual(XPEvent.objects.filter(user=self.user).count(), 0)

        self.client.force_authenticate(user=self.user)
        r_before = self.client.get("/api/ctf/leaderboard")
        self.assertEqual(len(r_before.data["rows"]), 1)
        self.assertFalse(r_before.data["opted_out"])

        self.client.patch(reverse("profile"), {"leaderboardOptOut": True}, format="json")
        r_after = self.client.get("/api/ctf/leaderboard")
        self.assertEqual(len(r_after.data["rows"]), 0)
        self.assertTrue(r_after.data["opted_out"])
