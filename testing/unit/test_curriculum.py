import datetime
from django.test import TestCase
from django.core.files.uploadedfile import SimpleUploadedFile

from cohorts.models import Cohort
from curriculum.models import Module, Lesson, Video, Notes, MCQ, ContentEvent

class CurriculumModelsTestCase(TestCase):
    def setUp(self):
        # Setup base cohort, module, and lesson
        self.cohort = Cohort.objects.create(
            name="Backend Cohort",
            slug="backend-cohort",
            color="blue",
            image="https://example.com/cover.png",
            duration="10 weeks",
            level="Intermediate",
            price=1000.0,
            original_price=1500.0
        )
        self.module = Module.objects.create(cohort=self.cohort, title="Module 1", order=1)
        self.lesson = Lesson.objects.create(module=self.module, title="Lesson 1", order=1)

    def test_video_url_fallbacks(self):
        """Verifies effective_video_url prioritizes uploaded file over manual URL."""
        video = Video.objects.create(
            lesson=self.lesson,
            title="Video 1",
            video_url="https://youtube.com/watch?v=123"
        )
        self.assertEqual(video.effective_video_url, "https://youtube.com/watch?v=123")

        # Mock an uploaded file
        video.video_file = SimpleUploadedFile("class.mp4", b"file_content", content_type="video/mp4")
        video.save()
        self.assertEqual(video.effective_video_url, video.video_file.url)

    def test_video_duration_seconds_display(self):
        """Verifies duration formatting converts raw seconds to H:MM:SS format."""
        video = Video.objects.create(
            lesson=self.lesson,
            title="Video 1",
            duration_seconds=3675  # 1 hour, 1 minute, 15 seconds
        )
        self.assertEqual(video.duration_display, "1:01:15")

    def test_notes_file_url_fallbacks(self):
        """Verifies effective_file_url prioritizes uploaded file over manual URL."""
        notes = Notes.objects.create(
            lesson=self.lesson,
            title="Syllabus Notes",
            file_url="https://example.com/notes.pdf"
        )
        self.assertEqual(notes.effective_file_url, "https://example.com/notes.pdf")

        # Mock an uploaded notes file
        notes.file = SimpleUploadedFile("notes.pdf", b"file_content", content_type="application/pdf")
        notes.save()
        self.assertEqual(notes.effective_file_url, notes.file.url)

    def test_notes_file_size_display_units(self):
        """Verifies file_size_display calculates human-readable size labels."""
        notes = Notes.objects.create(lesson=self.lesson, title="Syllabus Notes")

        # Test Bytes
        notes.file_size_bytes = 512
        self.assertEqual(notes.file_size_display, "512 B")

        # Test Kilobytes
        notes.file_size_bytes = 1024 * 1.5
        self.assertEqual(notes.file_size_display, "1.5 KB")

        # Test Megabytes
        notes.file_size_bytes = 1024 * 1024 * 2.8
        self.assertEqual(notes.file_size_display, "2.8 MB")


class CurriculumSignalsTestCase(TestCase):
    def setUp(self):
        self.cohort = Cohort.objects.create(
            name="DSA Cohort",
            slug="dsa-cohort",
            color="red",
            image="https://example.com/cover.png",
            duration="8 weeks",
            level="Advanced",
            price=10.0,
            original_price=20.0
        )
        self.module = Module.objects.create(cohort=self.cohort, title="System Basics", order=1)
        self.lesson = Lesson.objects.create(module=self.module, title="Lesson A", order=1, is_published=True)

    def test_video_creation_triggers_content_event(self):
        """Verifies post_save on Video triggers an automated ContentEvent for published lessons."""
        self.assertEqual(ContentEvent.objects.count(), 0)

        # Create a video linked to the published lesson
        Video.objects.create(lesson=self.lesson, title="Class A Video")

        # Event should be automatically created by the signal
        self.assertEqual(ContentEvent.objects.count(), 1)
        event = ContentEvent.objects.first()
        self.assertEqual(event.event_type, "video")
        self.assertEqual(event.title, "New class: Lesson A")
        self.assertEqual(event.date, datetime.date.today())

    def test_unpublished_lesson_does_not_trigger_event(self):
        """Verifies no event is generated when the lesson is not published."""
        unpublished_lesson = Lesson.objects.create(module=self.module, title="Lesson B", order=2, is_published=False)
        self.assertEqual(ContentEvent.objects.filter(lesson=unpublished_lesson).count(), 0)

        # Create a video attached to the unpublished lesson
        Video.objects.create(lesson=unpublished_lesson, title="Class B Video")

        # Signal should skip creating events because is_published=False
        self.assertEqual(ContentEvent.objects.filter(lesson=unpublished_lesson).count(), 0)
