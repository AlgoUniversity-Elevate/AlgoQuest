from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from cohorts.models import Cohort
from batches.models import Batch, BatchEnrollment
from curriculum.models import Module, Lesson
from progress.models import LessonProgress
from announcements.models import Announcement
from announcements.services.delivery import get_announcement_recipients


User = get_user_model()


class AnnouncementRecipientTests(TestCase):

    def setUp(self):
        self.cohort = Cohort.objects.create(
            name='Test Cohort',
            slug='test-cohort',
            description='Test description',
            color='blue',
            image='https://example.com/image.jpg',
            duration='10 weeks',
            level='Beginner',
            start_date='January 2027',
            price=1000,
            original_price=1500,
        )

        self.batch_a = Batch.objects.create(
            cohort=self.cohort,
            name='Batch A',
            start_date=date.today(),
        )

        self.batch_b = Batch.objects.create(
            cohort=self.cohort,
            name='Batch B',
            start_date=date.today(),
        )

        self.student_a = User.objects.create_user(
            username='student_a',
            email='student_a@example.com',
            password='testpassword123',
        )

        self.student_b = User.objects.create_user(
            username='student_b',
            email='student_b@example.com',
            password='testpassword123',
        )

        BatchEnrollment.objects.create(
            user=self.student_a,
            batch=self.batch_a,
        )

        BatchEnrollment.objects.create(
            user=self.student_b,
            batch=self.batch_b,
        )

        self.module = Module.objects.create(
            cohort=self.cohort,
            title='Test Module',
            is_published=True,
        )

        self.lesson = Lesson.objects.create(
            module=self.module,
            title='Test Lesson',
            is_published=True,
        )

        self.announcement = Announcement.objects.create(
            title='Test Announcement',
            message='This is a test announcement.',
            batch=self.batch_a,
        )

    def test_only_selected_batch_receives_announcement(self):
        recipients = get_announcement_recipients(
            self.announcement
        )

        self.assertEqual(
            [user.id for user in recipients],
            [self.student_a.id],
        )

    def test_all_progress_segment(self):
        self.announcement.progress_segment = 'all'

        recipients = get_announcement_recipients(
            self.announcement
        )

        self.assertIn(self.student_a, recipients)
        self.assertNotIn(self.student_b, recipients)

    def test_not_started_progress_segment(self):
        self.announcement.progress_segment = 'not_started'

        recipients = get_announcement_recipients(
            self.announcement
        )

        self.assertIn(self.student_a, recipients)

    def test_in_progress_progress_segment(self):
        self.announcement.progress_segment = 'in_progress'

        LessonProgress.objects.create(
            user=self.student_a,
            lesson=self.lesson,
            completed=False,
        )

        recipients = get_announcement_recipients(
            self.announcement
        )

        self.assertIn(self.student_a, recipients)

    def test_completed_progress_segment(self):
        self.announcement.progress_segment = 'completed'

        LessonProgress.objects.create(
            user=self.student_a,
            lesson=self.lesson,
            completed=True,
        )

        recipients = get_announcement_recipients(
            self.announcement
        )

        self.assertIn(self.student_a, recipients)
