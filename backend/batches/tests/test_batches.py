from datetime import date
from decimal import Decimal

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase

from batches.models import Batch, BatchEnrollment
from enrollments.models import Enrollment
from test_support.factories import (
    create_batch,
    create_batch_enrollment,
    create_cohort,
    create_enrollment,
    create_user,
)


class BatchModelTests(TestCase):
    def test_str(self):
        cohort = create_cohort(name='Batch Cohort')
        batch = create_batch(cohort, name='Morning Batch')
        self.assertIn('Morning Batch', str(batch))

    def test_unique_together_cohort_name(self):
        cohort = create_cohort()
        create_batch(cohort, name='Batch 1')
        with self.assertRaises(Exception):
            create_batch(cohort, name='Batch 1')


class BatchEnrollmentSignalTests(TestCase):
    def test_auto_enroll_in_cohort_on_batch_assignment(self):
        user = create_user()
        cohort = create_cohort()
        batch = create_batch(cohort)
        self.assertFalse(Enrollment.objects.filter(user=user, cohort=cohort).exists())
        create_batch_enrollment(user, batch)
        enrollment = Enrollment.objects.get(user=user, cohort=cohort)
        self.assertEqual(enrollment.status, 'active')
        self.assertEqual(enrollment.amount, Decimal('0'))

    def test_does_not_duplicate_existing_enrollment(self):
        user = create_user()
        cohort = create_cohort()
        batch = create_batch(cohort)
        create_enrollment(user, cohort, amount=Decimal('5000.00'))
        create_batch_enrollment(user, batch)
        self.assertEqual(Enrollment.objects.filter(user=user, cohort=cohort).count(), 1)


class BatchViewTests(APITestCase):
    def setUp(self):
        self.user = create_user()
        self.cohort = create_cohort()
        self.batch = create_batch(self.cohort)
        create_batch_enrollment(self.user, self.batch)

    def test_my_batches_requires_auth(self):
        response = self.client.get('/api/batches/my')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_my_batches_returns_user_batches(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get('/api/batches/my')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_batch_detail_forbidden_when_not_enrolled(self):
        other = create_user(email='other@example.com')
        self.client.force_authenticate(user=other)
        response = self.client.get(f'/api/batches/{self.batch.id}')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_batch_detail_for_enrolled_user(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get(f'/api/batches/{self.batch.id}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
