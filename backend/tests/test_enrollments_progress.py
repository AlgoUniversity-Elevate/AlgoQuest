from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from cohorts.models import Cohort
from curriculum.models import Lesson, Module
from enrollments.models import Enrollment
from progress.models import (
    BookmarkedLesson,
    DailyActivity,
    LessonProgress,
    MCQAttempt,
    RecentlyViewedLesson,
    UserStreak,
)

User = get_user_model()


def make_test_cohort(slug="test-cohort-prog"):
    return Cohort.objects.create(
        name="Data Structures Mastery",
        slug=slug,
        description="Learn DSA from basics to advanced",
        color="from-green-500 to-emerald-500",
        image="https://example.com/dsa.png",
        duration="6 weeks",
        level="Beginner",
        start_date="2026-04-01",
        price=500,
        original_price=1000,
        is_active=True,
    )


class EnrollmentModelAndViewsTests(APITestCase):
    def setUp(self):
        self.cohort = make_test_cohort()
        self.user = User.objects.create_user(
            username="enroll-user@example.com",
            email="enroll-user@example.com",
            password="TestPassword123!",
        )

    def test_enrollment_model_creation_and_str(self):
        enrollment = Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            amount=500,
            status="active",
        )
        self.assertEqual(str(enrollment), f"{self.user.email} - {self.cohort.name}")

    def test_duplicate_enrollment_constraint(self):
        Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            amount=500,
            status="active",
        )
        with self.assertRaises(IntegrityError):
            Enrollment.objects.create(
                user=self.user,
                cohort=self.cohort,
                amount=500,
                status="active",
            )

    def test_enrollments_view_list_and_create(self):
        self.client.force_authenticate(user=self.user)

        # Initially empty list
        res_list = self.client.get(reverse("enrollments"))
        self.assertEqual(res_list.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_list.data["enrollments"]), 0)

        # Create enrollment
        res_create = self.client.post(reverse("enrollments"), {
            "cohortId": self.cohort.slug,
            "cohortSlug": self.cohort.slug,
            "amount": "500",
        }, format="json")
        self.assertEqual(res_create.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            Enrollment.objects.filter(user=self.user, cohort=self.cohort, status="active").exists()
        )

        # Now list returns 1 enrollment
        res_list_after = self.client.get(reverse("enrollments"))
        self.assertEqual(len(res_list_after.data["enrollments"]), 1)

    def test_cannot_self_enroll_in_inactive_cohort(self):
        self.client.force_authenticate(user=self.user)
        self.cohort.is_active = False
        self.cohort.save()
        res = self.client.post(reverse("enrollments"), {
            "cohortId": self.cohort.slug,
            "cohortSlug": self.cohort.slug,
        }, format="json")
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(Enrollment.objects.filter(user=self.user, cohort=self.cohort).exists())

    def test_check_enrollment_requires_cohort_and_hides_anonymous_membership(self):
        url = reverse("enrollment-check")
        self.assertEqual(self.client.get(url).status_code, status.HTTP_400_BAD_REQUEST)
        response = self.client.get(url, {"cohortId": self.cohort.slug})
        self.assertEqual(response.data, {"enrolled": False, "authenticated": False})

    def test_check_enrollment_by_id_and_slug(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("enrollment-check")
        for key in ("missing", self.cohort.slug):
            response = self.client.get(url, {"cohortId": key})
            self.assertEqual(response.data, {"enrolled": False, "authenticated": True})

        payload = {"cohortId": str(self.cohort.id), "cohortSlug": self.cohort.slug}
        created = self.client.post(reverse("enrollments"), payload, format="json")
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        for key in (self.cohort.slug, self.cohort.id):
            response = self.client.get(url, {"cohortId": key})
            self.assertTrue(response.data["authenticated"])
            self.assertTrue(response.data["enrolled"])
            self.assertEqual(response.data["enrollment"], created.data["enrollment"])

        duplicate = self.client.post(reverse("enrollments"), payload, format="json")
        self.assertEqual(duplicate.status_code, status.HTTP_400_BAD_REQUEST)
        self.cohort.refresh_from_db()
        self.assertEqual(self.cohort.enrolled_count, 1)

    def test_invalid_enrollment_does_not_create_a_record(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(reverse("enrollments"), {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Enrollment.objects.filter(user=self.user).exists())

    def test_enrollments_view_requires_authentication(self):
        res = self.client.get(reverse("enrollments"))
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class ProgressModelsAndViewsTests(APITestCase):
    def setUp(self):
        self.cohort = make_test_cohort("progress-cohort")
        self.module = Module.objects.create(
            cohort=self.cohort,
            title="Module 1: Arrays",
            order=1,
            is_published=True,
        )
        self.lesson1 = Lesson.objects.create(
            module=self.module,
            title="Array Basics",
            order=1,
            lesson_type="video",
            is_published=True,
        )
        self.lesson2 = Lesson.objects.create(
            module=self.module,
            title="Two Pointer Technique",
            order=2,
            lesson_type="mcq",
            is_published=True,
        )
        self.user = User.objects.create_user(
            username="prog-user@example.com",
            email="prog-user@example.com",
            password="TestPassword123!",
        )

    def test_lesson_progress_model_constraints_and_str(self):
        lp = LessonProgress.objects.create(
            user=self.user,
            lesson=self.lesson1,
            completed=True,
            completed_at=timezone.now(),
            video_completed=True,
        )
        self.assertIn("✓", str(lp))

        # Duplicate (user, lesson) constraint raises IntegrityError
        with self.assertRaises(IntegrityError):
            LessonProgress.objects.create(
                user=self.user,
                lesson=self.lesson1,
                completed=False,
            )

    def test_mcq_attempt_and_user_streak_models(self):
        attempt = MCQAttempt.objects.create(
            user=self.user,
            lesson=self.lesson2,
            score=3,
            total=4,
        )
        self.assertEqual(str(attempt), f"{self.user.email} — {self.lesson2.title} (3/4)")

        streak = UserStreak.objects.create(
            user=self.user,
            current_streak=3,
            longest_streak=5,
        )
        self.assertIn("streak: 3", str(streak))

    def test_daily_activity_model(self):
        today = timezone.now().date()
        act = DailyActivity.objects.create(
            user=self.user,
            date=today,
            lessons_completed=2,
            minutes_spent=30,
        )
        self.assertEqual(str(act), f"{self.user.email} — {today} (2 lessons)")

        # Unique together constraint on (user, date)
        with self.assertRaises(IntegrityError):
            DailyActivity.objects.create(
                user=self.user,
                date=today,
                lessons_completed=1,
            )

    def test_recently_viewed_and_bookmarked_lesson_models(self):
        rv = RecentlyViewedLesson.objects.create(
            user=self.user,
            lesson=self.lesson1,
            cohort=self.cohort,
        )
        self.assertIn(self.lesson1.title, str(rv))

        bm = BookmarkedLesson.objects.create(
            user=self.user,
            lesson=self.lesson1,
        )
        self.assertIn("bookmarked", str(bm))

    def test_continue_learning_view(self):
        self.client.force_authenticate(user=self.user)

        # 403 when unenrolled
        res_unauth = self.client.get(
            reverse("continue-learning", args=[self.cohort.slug])
        )
        self.assertEqual(res_unauth.status_code, status.HTTP_403_FORBIDDEN)

        # Enroll user
        Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            amount=500,
            status="active",
        )

        res = self.client.get(
            reverse("continue-learning", args=[self.cohort.slug])
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["nextLessonId"], self.lesson1.id)
        self.assertEqual(res.data["progressPercent"], 0.0)

    def test_mark_lesson_complete_updates_progress_and_streak(self):
        self.client.force_authenticate(user=self.user)
        Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            amount=500,
            status="active",
        )

        # Complete lesson 1
        res = self.client.patch(
            reverse("lesson-complete", args=[self.lesson1.id]),
            {"completed": True},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data["completed"])
        self.assertEqual(res.data["streakDay"], 1)

        # UserStreak updated
        streak = UserStreak.objects.get(user=self.user)
        self.assertEqual(streak.current_streak, 1)

    def test_submit_mcq_view(self):
        self.client.force_authenticate(user=self.user)
        Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            amount=500,
            status="active",
        )

        res = self.client.post(
            reverse("lesson-mcq-submit", args=[self.lesson2.id]),
            {"score": 5, "total": 5},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            MCQAttempt.objects.filter(user=self.user, lesson=self.lesson2, score=5).exists()
        )

    def test_toggle_bookmark_view(self):
        self.client.force_authenticate(user=self.user)

        # Bookmark
        res_bm = self.client.post(reverse("toggle-bookmark", args=[self.lesson1.id]))
        self.assertEqual(res_bm.status_code, status.HTTP_200_OK)
        self.assertTrue(res_bm.data["isBookmarked"])
        self.assertTrue(BookmarkedLesson.objects.filter(user=self.user, lesson=self.lesson1).exists())

        # Un-bookmark
        res_unbm = self.client.post(reverse("toggle-bookmark", args=[self.lesson1.id]))
        self.assertEqual(res_unbm.status_code, status.HTTP_200_OK)
        self.assertFalse(res_unbm.data["isBookmarked"])
        self.assertFalse(BookmarkedLesson.objects.filter(user=self.user, lesson=self.lesson1).exists())

    def test_recent_lessons_view(self):
        self.client.force_authenticate(user=self.user)

        # Sync recent lesson
        res_sync = self.client.post(reverse("recent-lessons"), {
            "lessonId": self.lesson1.id,
            "cohortSlug": self.cohort.slug,
        }, format="json")
        self.assertEqual(res_sync.status_code, status.HTTP_200_OK)

        # Get recent lessons
        res_get = self.client.get(reverse("recent-lessons"))
        self.assertEqual(res_get.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_get.data), 1)
        self.assertEqual(res_get.data[0]["lessonId"], self.lesson1.id)

    def test_profile_view_aggregation(self):
        self.client.force_authenticate(user=self.user)
        Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            amount=500,
            status="active",
        )
        LessonProgress.objects.create(
            user=self.user,
            lesson=self.lesson1,
            completed=True,
            completed_at=timezone.now(),
        )

        res = self.client.get(reverse("profile"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["stats"]["lessonsCompleted"], 1)
        self.assertIn("badges", res.data)
        self.assertIn("activityHeatmap", res.data)
