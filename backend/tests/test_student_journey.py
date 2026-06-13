from uuid import uuid4

from decimal import Decimal

from rest_framework import status
from rest_framework.test import APITestCase

from cohorts.models import Cohort
from curriculum.models import Lesson, Module
from knowledge_base.models import KnowledgeBase, KnowledgeBaseArticle


class StudentJourneyIntegrationTests(APITestCase):
    def setUp(self):
        self.cohort = Cohort.objects.create(
            name='Integration Cohort',
            slug='integration-cohort',
            description='Cohort used for integration testing',
            color='from-blue-500 to-purple-500',
            image='https://example.com/image.jpg',
            duration='12 weeks',
            level='Beginner',
            start_date='Jan 2026',
            price=Decimal('9999.00'),
            original_price=Decimal('14999.00'),
            is_active=True,
        )
        self.knowledge_base = KnowledgeBase.objects.create(
            cohort=self.cohort,
            title='Integration KB',
            description='Knowledge base used for integration testing',
            is_active=True,
        )
        KnowledgeBaseArticle.objects.create(
            knowledge_base=self.knowledge_base,
            title='Getting Started',
            content='# Getting Started',
            order=1,
            is_published=True,
        )
        self.module = Module.objects.create(
            cohort=self.cohort,
            title='Integration Module',
            order=1,
            is_published=True,
        )
        self.lesson = Lesson.objects.create(
            module=self.module,
            title='Integration Lesson',
            order=1,
            lesson_type='video',
            is_published=True,
        )

    def _signup_and_authenticate(self):
        email = f"integration-{uuid4().hex}@example.com"
        response = self.client.post(
            '/api/auth/signup',
            {
                'name': 'Integration User',
                'email': email,
                'password': 'secret12',
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['token']}")

    def _enroll(self):
        response = self.client.post(
            '/api/enrollments',
            {
                'cohortId': self.cohort.slug,
                'cohortSlug': self.cohort.slug,
                'amount': '9999.00',
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)

    def test_enrollment_unlocks_protected_content(self):
        self._signup_and_authenticate()

        before = self.client.get(f'/api/knowledge-base/{self.cohort.slug}')
        self.assertEqual(before.status_code, status.HTTP_403_FORBIDDEN)

        self._enroll()
        self.cohort.refresh_from_db()
        self.assertEqual(self.cohort.enrolled_count, 1)

        kb_response = self.client.get(f'/api/knowledge-base/{self.cohort.slug}')
        self.assertEqual(kb_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(kb_response.data['knowledgeBase']['articles']), 1)

        lesson_response = self.client.get(
            f'/api/curriculum/{self.cohort.slug}/lesson/{self.lesson.id}'
        )
        self.assertEqual(lesson_response.status_code, status.HTTP_200_OK)
        self.assertEqual(lesson_response.data['lesson']['id'], self.lesson.id)

    def test_completed_lesson_updates_profile_stats(self):
        self._signup_and_authenticate()
        self._enroll()

        complete_response = self.client.patch(
            f'/api/progress/lesson/{self.lesson.id}/complete',
            {'completed': True},
            format='json',
        )
        self.assertEqual(complete_response.status_code, status.HTTP_200_OK, complete_response.data)

        profile_response = self.client.get('/api/profile')
        self.assertEqual(profile_response.status_code, status.HTTP_200_OK)
        self.assertEqual(profile_response.data['stats']['totalEnrollments'], 1)
        self.assertEqual(profile_response.data['stats']['lessonsCompleted'], 1)
        self.assertEqual(profile_response.data['enrollments'][0]['progressPercent'], 100.0)

        first_step = next(
            badge for badge in profile_response.data['badges'] if badge['id'] == 'first_step'
        )
        self.assertTrue(first_step['unlocked'])
