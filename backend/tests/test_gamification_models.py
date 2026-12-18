# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import datetime
from datetime import timedelta

from django.contrib.admin.sites import AdminSite
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import RequestFactory, TestCase
from django.utils import timezone

from cohorts.models import Cohort
from gamification.admin import XPEventAdmin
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

User = get_user_model()


def _make_user(email="gamer@example.com"):
    return User.objects.create_user(
        username=email,
        email=email,
        password="TestPassword123!",
    )


def _make_cohort(slug="dsa-cohort"):
    return Cohort.objects.create(
        name="DSA Cohort",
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


class GamificationModelsAndConstraintsTests(TestCase):
    def setUp(self):
        self.user = _make_user()
        self.cohort = _make_cohort()

    def test_user_leaderboard_opt_out_defaults_false(self):
        self.assertFalse(self.user.leaderboard_opt_out)

    def test_user_gamification_constraints(self):
        profile = UserGamification.objects.create(user=self.user, total_xp=100, level=2, freeze_tokens=2)
        self.assertEqual(profile.freeze_tokens, 2)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                UserGamification.objects.create(user=self.user)

        other = _make_user("other-gam@example.com")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                UserGamification.objects.create(user=other, freeze_tokens=3)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                UserGamification.objects.create(user=other, level=0)

    def test_xp_event_constraints_and_immutability(self):
        event = XPEvent.objects.create(
            user=self.user,
            cohort=self.cohort,
            source_type=XPEvent.SOURCE_LESSON_COMPLETE,
            amount=25,
            idempotency_key="lesson_complete:1",
        )

        # Duplicate idempotency key for same user fails
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                XPEvent.objects.create(
                    user=self.user,
                    source_type=XPEvent.SOURCE_LESSON_COMPLETE,
                    amount=25,
                    idempotency_key="lesson_complete:1",
                )

        # Non-positive XP amount fails
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                XPEvent.objects.create(
                    user=self.user,
                    source_type=XPEvent.SOURCE_LESSON_COMPLETE,
                    amount=0,
                    idempotency_key="lesson_complete:2",
                )

        # Direct save/delete/queryset update/delete/bulk_update are blocked
        event.amount = 999
        with self.assertRaises(ValidationError):
            event.save()
        with self.assertRaises(ValidationError):
            event.delete()
        with self.assertRaises(ValidationError):
            XPEvent.objects.filter(pk=event.pk).update(amount=999)
        with self.assertRaises(ValidationError):
            XPEvent.objects.filter(pk=event.pk).delete()
        with self.assertRaises(ValidationError):
            XPEvent.objects.bulk_update([event], ["amount"])

        # Admin is read-only
        admin_obj = XPEventAdmin(XPEvent, AdminSite())
        req = RequestFactory().get("/")
        req.user = self.user
        self.assertFalse(admin_obj.has_add_permission(req))
        self.assertFalse(admin_obj.has_change_permission(req, event))
        self.assertFalse(admin_obj.has_delete_permission(req, event))

        # Deleting the owning user still cascades cleanly
        self.user.delete()
        self.assertEqual(XPEvent.objects.count(), 0)

    def test_streak_freeze_log_uniqueness(self):
        day = datetime.date(2026, 12, 17)
        StreakFreezeLog.objects.create(user=self.user, covered_date=day)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                StreakFreezeLog.objects.create(user=self.user, covered_date=day)

    def test_quest_definition_user_quest_and_contribution_constraints(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                QuestDefinition.objects.create(
                    slug="bad-target",
                    title="Bad Target",
                    period=QuestDefinition.PERIOD_DAILY,
                    metric=QuestDefinition.METRIC_LESSONS_COMPLETED,
                    target_value=0,
                    xp_reward=25,
                )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                QuestDefinition.objects.create(
                    slug="bad-xp",
                    title="Bad XP",
                    period=QuestDefinition.PERIOD_DAILY,
                    metric=QuestDefinition.METRIC_LESSONS_COMPLETED,
                    target_value=1,
                    xp_reward=0,
                )

        qdef = QuestDefinition.objects.create(
            slug="daily-lesson-1",
            title="Complete 1 lesson",
            period=QuestDefinition.PERIOD_DAILY,
            metric=QuestDefinition.METRIC_LESSONS_COMPLETED,
            target_value=1,
            xp_reward=25,
        )

        start = datetime.date(2026, 12, 14)
        end = datetime.date(2026, 12, 20)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                UserQuest.objects.create(
                    user=self.user,
                    quest=qdef,
                    period_start=end,
                    period_end=start,
                )

        uq = UserQuest.objects.create(
            user=self.user,
            quest=qdef,
            period_start=start,
            period_end=end,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                UserQuest.objects.create(
                    user=self.user,
                    quest=qdef,
                    period_start=start,
                    period_end=end,
                )

        QuestContribution.objects.create(user_quest=uq, contribution_key="lesson:10")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                QuestContribution.objects.create(user_quest=uq, contribution_key="lesson:10")

    def test_season_and_nullable_cohort_standing_uniqueness(self):
        now = timezone.now()
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                LeaderboardSeason.objects.create(
                    slug="bad-season",
                    name="Bad Season",
                    starts_at=now,
                    ends_at=now,
                )

        season = LeaderboardSeason.objects.create(
            slug="winter-2026",
            name="Winter 2026",
            starts_at=now - timedelta(days=1),
            ends_at=now + timedelta(days=30),
        )

        # Global standing (cohort=None) is unique per (season, user)
        SeasonStanding.objects.create(season=season, cohort=None, user=self.user, xp=50)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                SeasonStanding.objects.create(season=season, cohort=None, user=self.user, xp=75)

        # Same user can also have a cohort-scoped standing, unique per (season, cohort, user)
        SeasonStanding.objects.create(season=season, cohort=self.cohort, user=self.user, xp=25)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                SeasonStanding.objects.create(season=season, cohort=self.cohort, user=self.user, xp=40)
