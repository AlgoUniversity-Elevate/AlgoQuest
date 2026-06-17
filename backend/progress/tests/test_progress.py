from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from progress.models import DailyActivity, LessonProgress
from progress.views import _modules_for_user
from test_support.factories import (
    create_cohort,
    create_enrollment,
    create_lesson,
    create_module,
    create_user,
)


class ModulesForUserTests(TestCase):
    def test_returns_cohort_wide_modules(self):
        user = create_user()
        cohort = create_cohort()
        module = create_module(cohort, title='Wide Module')
        create_enrollment(user, cohort)
        modules = list(_modules_for_user(cohort, user))
        self.assertEqual(len(modules), 1)
        self.assertEqual(modules[0].title, 'Wide Module')

    def test_excludes_unpublished_modules(self):
        user = create_user()
        cohort = create_cohort()
        create_module(cohort, is_published=False)
        create_enrollment(user, cohort)
        self.assertEqual(_modules_for_user(cohort, user).count(), 0)


class MarkLessonCompleteTests(APITestCase):
    def setUp(self):
        self.user = create_user()
        self.cohort = create_cohort()
        self.module = create_module(self.cohort)
        self.lesson = create_lesson(self.module)
        create_enrollment(self.user, self.cohort)
        self.client.force_authenticate(user=self.user)

    def test_404_unknown_lesson(self):
        response = self.client.patch('/api/progress/lesson/99999/complete', {
            'completed': True,
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_403_not_enrolled(self):
        outsider = create_user(email='out@example.com')
        self.client.force_authenticate(user=outsider)
        response = self.client.patch(
            f'/api/progress/lesson/{self.lesson.id}/complete',
            {'completed': True},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_rejects_non_boolean_completed_before_mutating_progress(self):
        response = self.client.patch(
            f'/api/progress/lesson/{self.lesson.id}/complete',
            {'completed': 'yes'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(LessonProgress.objects.count(), 0)
        self.assertEqual(DailyActivity.objects.count(), 0)

    def test_allows_completed_false_without_completion_side_effects(self):
        response = self.client.patch(
            f'/api/progress/lesson/{self.lesson.id}/complete',
            {'completed': False},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        progress = LessonProgress.objects.get(user=self.user, lesson=self.lesson)
        self.assertFalse(progress.completed)
        self.assertIsNone(progress.completed_at)
        self.assertEqual(DailyActivity.objects.count(), 0)


class ProfileViewTests(APITestCase):
    def setUp(self):
        self.user = create_user(first_name='Profile User', phone='1234567890')
        self.client.force_authenticate(user=self.user)

    def test_get_profile(self):
        response = self.client.get('/api/profile')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('user', response.data)
        self.assertIn('stats', response.data)
        self.assertIn('badges', response.data)

    def test_update_profile_name(self):
        response = self.client.patch('/api/profile', {
            'name': 'Updated Name',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Updated Name')

    def test_update_profile_partial_fields(self):
        response = self.client.patch('/api/profile', {
            'bio': 'Software engineer',
            'linkedinUrl': 'https://linkedin.com/in/test',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.bio, 'Software engineer')
        self.assertEqual(self.user.linkedin_url, 'https://linkedin.com/in/test')
