from datetime import date
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone

from curriculum.models import Module, Lesson
from cohorts.models import Cohort
from progress.models import MCQAttempt, UserStreak
from progress.serializers import MCQAttemptSerializer, UserStreakSerializer

User = get_user_model()

class ProgressSerializersTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="student@example.com",
            email="student@example.com",
            password="securepassword123"
        )
        self.cohort = Cohort.objects.create(
            name="Sample Cohort",
            slug="sample-cohort",
            color="blue",
            image="https://example.com/img.png",
            duration="4 weeks",
            level="Beginner",
            price=10.0,
            original_price=20.0
        )
        self.module = Module.objects.create(cohort=self.cohort, title="Module 1", order=1)
        self.lesson = Lesson.objects.create(module=self.module, title="Lesson 1", order=1)

    def test_mcq_attempt_serializer(self):
        """Verifies MCQAttempt fields are serialized correctly."""
        attempt = MCQAttempt.objects.create(
            user=self.user,
            lesson=self.lesson,
            score=4,
            total=5
        )
        serializer = MCQAttemptSerializer(instance=attempt)
        data = serializer.data

        self.assertEqual(data["score"], 4)
        self.assertEqual(data["total"], 5)
        self.assertEqual(data["lesson"], self.lesson.id)
        self.assertTrue(data["attempted_at"].startswith("202"))

    def test_user_streak_serializer(self):
        """Verifies UserStreak properties are mapped to serializer outputs."""
        streak = UserStreak.objects.create(
            user=self.user,
            current_streak=5,
            longest_streak=10,
            last_active_date=date(2026, 6, 30),
            total_active_days=15
        )
        serializer = UserStreakSerializer(instance=streak)
        data = serializer.data

        self.assertEqual(data["current_streak"], 5)
        self.assertEqual(data["longest_streak"], 10)
        self.assertEqual(data["last_active_date"], "2026-06-30")
        self.assertEqual(data["total_active_days"], 15)
