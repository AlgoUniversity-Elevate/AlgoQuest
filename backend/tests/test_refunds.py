# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from datetime import timedelta
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from curriculum.models import Lesson, Module
from enrollments.models import Enrollment, Refund
from progress.models import LessonProgress
from tests.test_enrollments_progress import make_test_cohort

User = get_user_model()


@override_settings(RAZORPAY_KEY_ID='rzp_test', RAZORPAY_KEY_SECRET='secret')
class RefundWorkflowTests(APITestCase):
    def setUp(self):
        self.cohort = make_test_cohort("refund-cohort")
        self.cohort.enrolled_count = 1
        self.cohort.save()
        self.user = User.objects.create_user(
            username="s@example.com", email="s@example.com", password="TestPassword123!")
        self.admin = User.objects.create_user(
            username="a@example.com", email="a@example.com", password="TestPassword123!",
            is_staff=True)
        self.enrollment = Enrollment.objects.create(
            user=self.user, cohort=self.cohort, amount=500, status='active',
            payment_id='pay_123')
        module = Module.objects.create(cohort=self.cohort, title='M', is_published=True)
        self.lessons = [
            Lesson.objects.create(module=module, title=f'L{i}', order=i, is_published=True)
            for i in range(10)
        ]
        self.url = f'/api/enrollments/{self.enrollment.id}/refund'

    def _request(self, **data):
        self.client.force_authenticate(self.user)
        return self.client.post(self.url, data, format='json')

    def test_eligible_request_creates_pending_refund(self):
        res = self._request(reason='Wrong course')
        self.assertEqual(res.status_code, 201)
        refund = Refund.objects.get()
        self.assertEqual(refund.status, 'pending')
        self.assertEqual(float(refund.amount), 500.0)
        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.status, 'active')  # access kept until approval

    def test_outside_window_rejected(self):
        Enrollment.objects.filter(pk=self.enrollment.pk).update(
            enrolled_at=timezone.now() - timedelta(days=8))
        res = self._request()
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.data['code'], 'not_eligible')

    def test_progress_over_limit_rejected(self):
        LessonProgress.objects.create(user=self.user, lesson=self.lessons[0], completed=True)
        res = self._request()  # 10% is not < 10%
        self.assertEqual(res.status_code, 400)

    def test_window_is_per_cohort(self):
        self.cohort.refund_window_days = 30
        self.cohort.save()
        Enrollment.objects.filter(pk=self.enrollment.pk).update(
            enrolled_at=timezone.now() - timedelta(days=20))
        self.assertEqual(self._request().status_code, 201)

    def test_duplicate_pending_blocked(self):
        self._request()
        self.assertEqual(self._request().status_code, 400)

    def test_free_enrollment_not_refundable(self):
        Enrollment.objects.filter(pk=self.enrollment.pk).update(amount=0)
        self.assertEqual(self._request().status_code, 400)

    def test_other_users_enrollment_404(self):
        other = User.objects.create_user(username="o@example.com", email="o@example.com", password="x")
        self.client.force_authenticate(other)
        self.assertEqual(self.client.post(self.url, {}, format='json').status_code, 404)

    def test_eligibility_endpoint(self):
        self.client.force_authenticate(self.user)
        res = self.client.get(self.url)
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.data['eligible'])
        self.assertEqual(res.data['windowDays'], 7)

    def test_non_admin_cannot_approve(self):
        self._request()
        refund = Refund.objects.get()
        self.client.force_authenticate(self.user)
        res = self.client.post(f'/api/admin/refunds/{refund.id}/approve', {}, format='json')
        self.assertEqual(res.status_code, 403)

    @patch('enrollments.refunds.requests.post')
    def test_approve_revokes_access_and_records_audit(self, post):
        post.return_value = MagicMock(status_code=200, json=lambda: {'id': 'rfnd_1'})
        self._request()
        refund = Refund.objects.get()
        self.client.force_authenticate(self.admin)
        res = self.client.post(f'/api/admin/refunds/{refund.id}/approve', {'note': 'ok'}, format='json')
        self.assertEqual(res.status_code, 200)
        refund.refresh_from_db()
        self.enrollment.refresh_from_db()
        self.cohort.refresh_from_db()
        self.assertEqual(refund.status, 'approved')
        self.assertEqual(refund.reviewed_by, self.admin)
        self.assertIsNotNone(refund.reviewed_at)
        self.assertEqual(refund.razorpay_refund_id, 'rfnd_1')
        self.assertEqual(self.enrollment.status, 'refunded')
        self.assertEqual(self.cohort.enrolled_count, 0)
        self.assertEqual(post.call_args.kwargs['json']['amount'], 50000)
        self.assertEqual(len(mail.outbox), 1)
        # access revoked: curriculum-gated endpoints require active/completed
        self.client.force_authenticate(self.user)
        self.assertEqual(
            self.client.get(f'/api/progress/{self.cohort.slug}/continue-learning').status_code, 403)

    @patch('enrollments.refunds.requests.post')
    def test_razorpay_failure_keeps_access(self, post):
        post.return_value = MagicMock(
            status_code=400, json=lambda: {'error': {'description': 'Already refunded'}})
        self._request()
        refund = Refund.objects.get()
        self.client.force_authenticate(self.admin)
        res = self.client.post(f'/api/admin/refunds/{refund.id}/approve', {}, format='json')
        self.assertEqual(res.status_code, 502)
        refund.refresh_from_db()
        self.enrollment.refresh_from_db()
        self.assertEqual(refund.status, 'pending')
        self.assertIn('Already refunded', refund.failure_reason)
        self.assertEqual(self.enrollment.status, 'active')

    def test_reject_keeps_access_and_emails(self):
        self._request()
        refund = Refund.objects.get()
        self.client.force_authenticate(self.admin)
        res = self.client.post(f'/api/admin/refunds/{refund.id}/reject', {'note': 'Policy'}, format='json')
        self.assertEqual(res.status_code, 200)
        refund.refresh_from_db()
        self.enrollment.refresh_from_db()
        self.assertEqual(refund.status, 'rejected')
        self.assertEqual(refund.reviewed_by, self.admin)
        self.assertEqual(self.enrollment.status, 'active')
        self.assertEqual(len(mail.outbox), 1)

    @patch('enrollments.refunds.requests.post')
    def test_cannot_decide_twice(self, post):
        post.return_value = MagicMock(status_code=200, json=lambda: {'id': 'rfnd_1'})
        self._request()
        refund = Refund.objects.get()
        self.client.force_authenticate(self.admin)
        self.client.post(f'/api/admin/refunds/{refund.id}/approve', {}, format='json')
        res = self.client.post(f'/api/admin/refunds/{refund.id}/approve', {}, format='json')
        self.assertEqual(res.status_code, 409)
        self.assertEqual(post.call_count, 1)
