from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from progress.models import UserStreak
from progress.streaks import record_streak_activity


User = get_user_model()


class FlashcardStreakTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="streak@example.com",
            email="streak@example.com",
            password="TestPassword123!"
        )
        self.today = timezone.now().date()

    def test_first_review_streak(self):
        result = record_streak_activity(self.user)

        self.assertEqual(result, 1)

        streak = UserStreak.objects.get(user=self.user)

        self.assertEqual(streak.total_active_days, 1)
        self.assertEqual(streak.longest_streak, 1)

    def test_same_day_streak(self):
        record_streak_activity(self.user)
        record_streak_activity(self.user)
        record_streak_activity(self.user)

        streak = UserStreak.objects.get(user=self.user)

        self.assertEqual(streak.current_streak, 1)
        self.assertEqual(streak.total_active_days, 1)

    def test_consecutive_day_streak(self):
        UserStreak.objects.update_or_create(
            user=self.user,
            defaults={
                "current_streak": 5,
                "longest_streak": 5,
                "total_active_days": 5,
                "last_active_date": self.today - timedelta(days=1)
            }
        )

        result = record_streak_activity(self.user)

        self.assertEqual(result, 6)

    def test_missed_day_resets_streak(self):
        UserStreak.objects.update_or_create(
            user=self.user,
            defaults={
                "current_streak": 10,
                "longest_streak": 10,
                "total_active_days": 10,
                "last_active_date": self.today - timedelta(days=3)
            }
        )

        result = record_streak_activity(self.user)

        streak = UserStreak.objects.get(user=self.user)

        self.assertEqual(result, 1)
        self.assertEqual(streak.longest_streak, 10)
        self.assertEqual(streak.total_active_days, 11)

    def test_week_achievement(self):
        UserStreak.objects.update_or_create(
            user=self.user,
            defaults={
                "current_streak": 6,
                "longest_streak": 6,
                "total_active_days": 6,
                "last_active_date": self.today - timedelta(days=1)
            }
        )

        record_streak_activity(self.user)

        streak = UserStreak.objects.get(user=self.user)

        self.assertEqual(streak.current_streak, 7)
        self.assertIsNotNone(streak.week_unlocked_at)

    def test_month_achievement(self):
        UserStreak.objects.update_or_create(
            user=self.user,
            defaults={
                "current_streak": 29,
                "longest_streak": 29,
                "total_active_days": 29,
                "last_active_date": self.today - timedelta(days=1)
            }
        )

        record_streak_activity(self.user)

        streak = UserStreak.objects.get(user=self.user)

        self.assertEqual(streak.current_streak, 30)
        self.assertIsNotNone(streak.month_unlocked_at)