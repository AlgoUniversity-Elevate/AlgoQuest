from decimal import Decimal

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase

from enrollments.models import Enrollment
from test_support.factories import create_cohort, create_enrollment, create_user


class EnrollmentModelTests(TestCase):
    def test_str(self):
        user = create_user(email='enroll@example.com')
        cohort = create_cohort()
        enrollment = create_enrollment(user, cohort)
        self.assertIn('enroll@example.com', str(enrollment))
        self.assertIn('Test Cohort', str(enrollment))

    def test_unique_together_user_cohort(self):
        user = create_user()
        cohort = create_cohort()
        create_enrollment(user, cohort)
        with self.assertRaises(Exception):
            create_enrollment(user, cohort)


class EnrollmentSerializerTests(TestCase):
    def test_camel_case_output(self):
        from enrollments.serializers import EnrollmentSerializer

        user = create_user()
        cohort = create_cohort()
        enrollment = create_enrollment(user, cohort, amount=Decimal('5000.00'))
        data = EnrollmentSerializer(enrollment).data
        self.assertEqual(data['cohortSlug'], cohort.slug)
        self.assertEqual(data['amount'], 5000.0)
        self.assertIn('enrolledAt', data)


class EnrollmentViewTests(APITestCase):
    def setUp(self):
        self.user = create_user(email='student@example.com', password='pass123456')
        self.cohort = create_cohort(slug='enroll-cohort')
        self.client.force_authenticate(user=self.user)

    def test_list_requires_auth(self):
        self.client.force_authenticate(user=None)
        response = self.client.get('/api/enrollments')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_returns_user_enrollments(self):
        create_enrollment(self.user, self.cohort)
        response = self.client.get('/api/enrollments')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['enrollments']), 1)

    def test_create_enrollment_by_slug(self):
        response = self.client.post('/api/enrollments', {
            'cohortId': 'enroll-cohort',
            'cohortSlug': 'enroll-cohort',
            'amount': '9999.00',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.cohort.refresh_from_db()
        self.assertEqual(self.cohort.enrolled_count, 1)

    def test_create_enrollment_by_numeric_id(self):
        response = self.client.post('/api/enrollments', {
            'cohortId': str(self.cohort.id),
            'cohortSlug': self.cohort.slug,
            'amount': '9999.00',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_create_rejects_duplicate(self):
        create_enrollment(self.user, self.cohort)
        response = self.client.post('/api/enrollments', {
            'cohortId': self.cohort.slug,
            'cohortSlug': self.cohort.slug,
            'amount': '9999.00',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_404_unknown_cohort(self):
        response = self.client.post('/api/enrollments', {
            'cohortId': 'missing',
            'cohortSlug': 'missing',
            'amount': '9999.00',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class EnrollmentCheckTests(APITestCase):
    def setUp(self):
        self.user = create_user()
        self.cohort = create_cohort(slug='check-cohort')

    def test_missing_cohort_id(self):
        response = self.client.get('/api/enrollments/check')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unauthenticated_returns_not_enrolled(self):
        response = self.client.get('/api/enrollments/check', {'cohortId': 'check-cohort'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['enrolled'])
        self.assertFalse(response.data['authenticated'])

    def test_enrolled_user(self):
        create_enrollment(self.user, self.cohort)
        self.client.force_authenticate(user=self.user)
        response = self.client.get('/api/enrollments/check', {'cohortId': 'check-cohort'})
        self.assertTrue(response.data['enrolled'])
        self.assertTrue(response.data['authenticated'])

    def test_not_enrolled_authenticated(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get('/api/enrollments/check', {'cohortId': 'check-cohort'})
        self.assertFalse(response.data['enrolled'])
        self.assertTrue(response.data['authenticated'])
