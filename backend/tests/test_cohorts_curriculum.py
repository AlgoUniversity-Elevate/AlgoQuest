from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from cohorts.models import Cohort, PricingPlan
from curriculum.models import (
    HTMLEmbed,
    Lesson,
    LessonPost,
    LessonReply,
    MCQ,
    Module,
    Notes,
    Video,
    VideoNote,
    Flashcard,
    GeneratedQuizQuestion,
)
from enrollments.models import Enrollment

User = get_user_model()


def create_sample_cohort(slug="algo-test-cohort"):
    return Cohort.objects.create(
        name="Algorithms Mastery",
        slug=slug,
        description="Comprehensive algorithms course",
        color="from-cyan-500 to-blue-500",
        image="https://example.com/algo.png",
        duration="8 weeks",
        level="Intermediate",
        start_date="2026-03-01",
        price=1000,
        original_price=2000,
        is_active=True,
    )


class CohortsModelAndViewsTests(APITestCase):
    def setUp(self):
        self.cohort = create_sample_cohort()
        self.user = User.objects.create_user(
            username="student-cohort@example.com",
            email="student-cohort@example.com",
            password="TestPassword123!",
        )

    def test_cohort_str_and_pricing_plan(self):
        self.assertEqual(str(self.cohort), "Algorithms Mastery")

        plan = PricingPlan.objects.create(
            cohort=self.cohort,
            plan_id="upfront",
            name="One-time Payment",
            price=1000,
            total=1180,
            description="Full lifetime access",
            display_order=1,
        )
        self.assertEqual(str(plan), "Algorithms Mastery - One-time Payment")

        # Duplicate plan_id per cohort raises IntegrityError
        with self.assertRaises(IntegrityError):
            PricingPlan.objects.create(
                cohort=self.cohort,
                plan_id="upfront",
                name="Duplicate Plan",
                price=1000,
                total=1180,
                description="Duplicate",
            )

    def test_cohorts_list_view(self):
        response = self.client.get(reverse("cohorts-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        slugs = [c["slug"] for c in response.data["cohorts"]]
        self.assertIn(self.cohort.slug, slugs)

    def test_cohort_detail_view(self):
        response = self.client.get(reverse("cohort-detail", args=[self.cohort.slug]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["cohort"]["name"], "Algorithms Mastery")

    def test_cohort_detail_not_found(self):
        response = self.client.get(reverse("cohort-detail", args=["non-existent-slug"]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class CurriculumModelsAndViewsTests(APITestCase):
    def setUp(self):
        self.cohort = create_sample_cohort("curriculum-cohort")
        self.module = Module.objects.create(
            cohort=self.cohort,
            title="Module 1: Foundations",
            order=1,
            is_published=True,
        )
        self.lesson_preview = Lesson.objects.create(
            module=self.module,
            title="Lesson 1: Intro",
            order=1,
            lesson_type="video",
            is_published=True,
            is_free_preview=True,
        )
        self.lesson_locked = Lesson.objects.create(
            module=self.module,
            title="Lesson 2: Advanced",
            order=2,
            lesson_type="notes",
            is_published=True,
            is_free_preview=False,
        )
        self.user = User.objects.create_user(
            username="curr-student@example.com",
            email="curr-student@example.com",
            password="TestPassword123!",
        )

    def test_module_and_lesson_str(self):
        self.assertEqual(
            str(self.module),
            f"{self.cohort.name} — Module {self.module.order}: {self.module.title}",
        )
        self.assertEqual(
            str(self.lesson_preview),
            f"{self.module.title} — Lesson {self.lesson_preview.order}: {self.lesson_preview.title}",
        )

    def test_lesson_order_unique_within_module(self):
        with self.assertRaises(IntegrityError):
            Lesson.objects.create(
                module=self.module,
                title="Conflict",
                order=1,  # same order
                is_published=True,
            )

    def test_video_model_duration_display_and_url(self):
        video = Video.objects.create(
            lesson=self.lesson_preview,
            title="Intro Video",
            video_url="https://youtube.com/watch?v=123",
            duration_seconds=3665,
        )
        self.assertEqual(video.duration_display, "1:01:05")
        self.assertEqual(video.effective_video_url, "https://youtube.com/watch?v=123")
        self.assertEqual(str(video), "Video: Intro Video")

    def test_notes_model_file_size_display(self):
        notes = Notes.objects.create(
            lesson=self.lesson_locked,
            title="Cheat Sheet",
            file_url="https://example.com/sheet.pdf",
            file_type="pdf",
            file_size_bytes=2048 * 1024,  # 2MB
        )
        self.assertEqual(notes.file_size_display, "2.0 MB")
        self.assertEqual(notes.effective_file_url, "https://example.com/sheet.pdf")
        self.assertEqual(str(notes), "Notes: Cheat Sheet")

    def test_mcq_model(self):
        mcq = MCQ.objects.create(
            lesson=self.lesson_preview,
            question="What is O(1) complexity?",
            options=["Constant time", "Linear time", "Logarithmic time"],
            correct_answer=0,
            order=1,
        )
        self.assertEqual(mcq.correct_answer, 0)
        self.assertIn("What is O(1)", str(mcq))

    def test_html_embed_model(self):
        embed = HTMLEmbed.objects.create(
            lesson=self.lesson_preview,
            title="Demo",
            embed_html="<iframe></iframe>",
            order=1,
        )
        self.assertIn("Demo —", str(embed))

    def test_flashcard_model(self):
        fc = Flashcard.objects.create(
            user=self.user,
            lesson=self.lesson_preview,
            front="Binary Search time complexity?",
            back="O(log n)",
        )
        self.assertIn("Flashcard for", str(fc))

    def test_generated_quiz_question_unique_constraint(self):
        GeneratedQuizQuestion.objects.create(
            user=self.user,
            lesson=self.lesson_preview,
            question="Test question?",
            options=["A", "B"],
            correct_answer=0,
            explanation="Explanation",
            order=1,
        )
        with self.assertRaises(IntegrityError):
            GeneratedQuizQuestion.objects.create(
                user=self.user,
                lesson=self.lesson_preview,
                question="Duplicate order question",
                options=["A", "B"],
                correct_answer=0,
                explanation="Explanation",
                order=1,
            )

    def test_curriculum_detail_view_permissions(self):
        self.client.force_authenticate(user=self.user)
        res = self.client.get(reverse("curriculum-detail", args=[self.cohort.slug]))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertFalse(res.data["isEnrolled"])

        # After active enrollment:
        Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            amount=1000,
            status="active",
        )
        res_enrolled = self.client.get(reverse("curriculum-detail", args=[self.cohort.slug]))
        self.assertEqual(res_enrolled.status_code, status.HTTP_200_OK)
        self.assertTrue(res_enrolled.data["isEnrolled"])

    def test_lesson_detail_view_access(self):
        self.client.force_authenticate(user=self.user)

        # Free preview accessible without enrollment
        preview_res = self.client.get(
            reverse("lesson-detail", args=[self.cohort.slug, self.lesson_preview.id])
        )
        self.assertEqual(preview_res.status_code, status.HTTP_200_OK)

        # Locked lesson returns 403 for unenrolled user
        locked_res = self.client.get(
            reverse("lesson-detail", args=[self.cohort.slug, self.lesson_locked.id])
        )
        self.assertEqual(locked_res.status_code, status.HTTP_403_FORBIDDEN)

        # After enrollment, locked lesson becomes accessible
        Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            amount=1000,
            status="active",
        )
        unlocked_res = self.client.get(
            reverse("lesson-detail", args=[self.cohort.slug, self.lesson_locked.id])
        )
        self.assertEqual(unlocked_res.status_code, status.HTTP_200_OK)

    def test_lesson_notes_crud(self):
        self.client.force_authenticate(user=self.user)
        Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            amount=1000,
            status="active",
        )

        # Create video note
        create_res = self.client.post(
            reverse("lesson-notes", args=[self.cohort.slug, self.lesson_preview.id]),
            {"content": "Crucial point at 45 seconds", "timestamp": 45.0},
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        note_id = create_res.data["note"]["id"]

        # Fetch video notes
        fetch_res = self.client.get(
            reverse("lesson-notes", args=[self.cohort.slug, self.lesson_preview.id])
        )
        self.assertEqual(fetch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(fetch_res.data["notes"]), 1)

        # Delete video note
        del_res = self.client.delete(
            reverse("delete-lesson-note", args=[self.cohort.slug, self.lesson_preview.id, note_id])
        )
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(VideoNote.objects.filter(id=note_id).exists())

    def test_videonote_admin_changelist_search_and_read_only(self):
        other = User.objects.create_user(
            username="curr-other@example.com",
            email="curr-other@example.com",
            password="TestPassword123!",
        )
        for owner in (self.user, other):
            VideoNote.objects.create(
                user=owner,
                lesson=self.lesson_preview,
                cohort=self.cohort,
                content="binary search recap",
                timestamp=12.0,
            )
        admin_user = User.objects.create_superuser(
            username="curr-admin@example.com",
            email="curr-admin@example.com",
            password="TestPassword123!",
        )
        self.client.force_login(admin_user)

        changelist = reverse("admin:curriculum_videonote_changelist")
        response = self.client.get(changelist)
        self.assertContains(response, "curr-student@example.com")
        self.assertContains(response, "curr-other@example.com")
        self.assertContains(response, "binary search recap")

        response = self.client.get(changelist, {"q": "curr-student@example.com"})
        self.assertEqual(response.context["cl"].result_count, 1)
        self.assertNotContains(response, "curr-other@example.com")

        add_response = self.client.get(reverse("admin:curriculum_videonote_add"))
        self.assertEqual(add_response.status_code, status.HTTP_403_FORBIDDEN)

        note = VideoNote.objects.first()
        delete_response = self.client.get(
            reverse("admin:curriculum_videonote_delete", args=[note.pk])
        )
        self.assertEqual(delete_response.status_code, status.HTTP_403_FORBIDDEN)

    def test_lesson_discussion_post_and_reply(self):
        self.client.force_authenticate(user=self.user)
        Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            amount=1000,
            status="active",
        )

        # Post discussion
        post_res = self.client.post(
            reverse("lesson-discussion", args=[self.cohort.slug, self.lesson_preview.id]),
            {"content": "How do we handle edge cases?"},
            format="json",
        )
        self.assertEqual(post_res.status_code, status.HTTP_201_CREATED)
        post_id = post_res.data["post"]["id"]

        # Reply to discussion
        reply_res = self.client.post(
            reverse("lesson-post-reply", args=[self.cohort.slug, self.lesson_preview.id, post_id]),
            {"content": "Check null pointer checks first."},
            format="json",
        )
        self.assertEqual(reply_res.status_code, status.HTTP_201_CREATED)

        # Upvote post
        upvote_res = self.client.post(
            reverse("upvote-lesson-post", args=[self.cohort.slug, self.lesson_preview.id, post_id])
        )
        self.assertEqual(upvote_res.status_code, status.HTTP_200_OK)
        self.assertTrue(upvote_res.data["upvoted"])
