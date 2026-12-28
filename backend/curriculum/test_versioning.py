from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from cohorts.models import Cohort
from curriculum.models import (
    ContentRevision,
    Lesson,
    Module,
    Notes,
    publish_due_scheduled_lessons,
)

User = get_user_model()


class ContentVersioningTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            username='admin_ver',
            email='admin_ver@example.com',
            password='password123',
        )
        self.cohort = Cohort.objects.create(
            name='Test Cohort',
            slug='test-cohort-ver',
            price=0,
            original_price=0,
        )
        self.module = Module.objects.create(
            cohort=self.cohort,
            title='Module 1',
            order=1,
        )
        self.lesson = Lesson.objects.create(
            module=self.module,
            title='Original Lesson',
            description='Original description',
            order=1,
            publish_status='draft',
        )
        self.notes = Notes.objects.create(
            lesson=self.lesson,
            title='Original Notes',
            file_url='https://example.com/v1.pdf',
            order=1,
        )

    def test_lesson_revision_diff_and_restore(self):
        v1 = ContentRevision.create_for_lesson(self.lesson, user=self.admin_user, note='v1')
        self.lesson.title = 'Bad Edit'
        self.lesson.publish_status = 'published'
        self.lesson.save()
        v2 = ContentRevision.create_for_lesson(self.lesson, user=self.admin_user, note='v2')

        diff = v2.diff_from_previous()
        self.assertEqual(diff['title'], ('Original Lesson', 'Bad Edit'))
        self.assertEqual(diff['publish_status'], ('draft', 'published'))

        v1.restore(user=self.admin_user)
        self.lesson.refresh_from_db()
        self.assertEqual(self.lesson.title, 'Original Lesson')
        self.assertEqual(self.lesson.publish_status, 'draft')
        self.assertFalse(self.lesson.is_published)
        self.assertEqual(self.lesson.revisions.count(), 3)

    def test_notes_revision_diff_and_restore(self):
        v1 = ContentRevision.create_for_notes(self.notes, user=self.admin_user, note='v1')
        self.notes.title = 'Broken Notes'
        self.notes.file_url = 'https://example.com/broken.pdf'
        self.notes.save()
        v2 = ContentRevision.create_for_notes(self.notes, user=self.admin_user, note='v2')

        diff = v2.diff_from_previous()
        self.assertEqual(diff['title'], ('Original Notes', 'Broken Notes'))

        v1.restore(user=self.admin_user)
        self.notes.refresh_from_db()
        self.assertEqual(self.notes.title, 'Original Notes')
        self.assertEqual(self.notes.file_url, 'https://example.com/v1.pdf')
        self.assertEqual(self.notes.revisions.count(), 3)

    def test_scheduled_publish(self):
        self.lesson.publish_status = 'scheduled'
        self.lesson.scheduled_publish_at = timezone.now() - timedelta(minutes=5)
        self.lesson.save()
        self.assertFalse(self.lesson.is_published)

        published_count = publish_due_scheduled_lessons()
        self.assertEqual(published_count, 1)
        self.lesson.refresh_from_db()
        self.assertEqual(self.lesson.publish_status, 'published')
        self.assertTrue(self.lesson.is_published)

    def test_admin_one_click_restore_views(self):
        self.client.force_login(self.admin_user)

        v1_lesson = ContentRevision.create_for_lesson(self.lesson, user=self.admin_user)
        self.lesson.title = 'Edited in Admin'
        self.lesson.save()

        url = reverse('admin:curriculum_lesson_restore', args=[self.lesson.pk, v1_lesson.pk])
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)
        self.lesson.refresh_from_db()
        self.assertEqual(self.lesson.title, 'Original Lesson')

        v1_notes = ContentRevision.create_for_notes(self.notes, user=self.admin_user)
        self.notes.title = 'Edited Notes'
        self.notes.save()

        notes_url = reverse('admin:curriculum_notes_restore', args=[self.notes.pk, v1_notes.pk])
        resp = self.client.get(notes_url)
        self.assertEqual(resp.status_code, 302)
        self.notes.refresh_from_db()
        self.assertEqual(self.notes.title, 'Original Notes')
