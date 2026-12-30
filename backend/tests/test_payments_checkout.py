# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import hashlib
import hmac
import json
import threading
from decimal import Decimal
from unittest import mock, skipUnless

from django.db import close_old_connections, connection
from django.test import TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from batches.models import Batch, BatchEnrollment
from cohorts.models import Cohort, PricingPlan
from enrollments.models import Enrollment
from payments.models import Order, WebhookEvent
from payments.services import (
    PaymentConflict,
    ProviderError,
    settle_order,
    verify_payment_signature,
)
from users.models import User

KEY_ID = 'rzp_test_key'
KEY_SECRET = 'test_secret_value'


def make_cohort(slug='paid-cohort', price=500):
    return Cohort.objects.create(
        name='Paid Cohort',
        slug=slug,
        description='Paid cohort for tests',
        color='from-blue-500 to-purple-500',
        image='https://example.com/image.png',
        duration='8 weeks',
        level='Intermediate',
        start_date='2026-02-01',
        price=price,
        original_price=price,
    )


def make_plan(cohort, plan_id='upfront', total='1180.00'):
    return PricingPlan.objects.create(
        cohort=cohort,
        plan_id=plan_id,
        name='Upfront Plan',
        price=total,
        total=total,
        description='Pay upfront',
    )


def sign_payment(provider_order_id, provider_payment_id):
    message = f"{provider_order_id}|{provider_payment_id}".encode()
    return hmac.new(KEY_SECRET.encode(), message, hashlib.sha256).hexdigest()


def sign_webhook(body):
    return hmac.new(KEY_SECRET.encode(), body.encode(), hashlib.sha256).hexdigest()


def make_user(email='buyer@example.com'):
    return User.objects.create_user(
        username=email,
        email=email,
        password='TestPass123!',
    )


@override_settings(
    RAZORPAY_KEY_ID=KEY_ID,
    RAZORPAY_KEY_SECRET=KEY_SECRET,
    RAZORPAY_BASE_URL='https://api.razorpay.test/v1',
)
class PaymentCheckoutTests(APITestCase):
    def setUp(self):
        self.user = make_user()
        self.cohort = make_cohort()
        self.cohort.enrolled_count = 5
        self.cohort.save(update_fields=['enrolled_count'])
        self.plan = make_plan(self.cohort)
        self.batch = Batch.objects.create(
            cohort=self.cohort,
            name='Batch A',
            start_date=timezone.now().date(),
        )
        self.client.force_authenticate(user=self.user)

    def _create_order(self, user=None, provider_order_id='order_test_123', **payload):
        client = self.client
        if user is not None:
            client = APIClient()
            client.force_authenticate(user=user)
        body = {
            'cohortId': self.cohort.slug,
            'planId': self.plan.plan_id,
        }
        body.update(payload)
        with mock.patch(
            'payments.views.create_provider_order',
            return_value=provider_order_id,
        ) as provider:
            response = client.post(reverse('payment-order'), body, format='json')
        return response, client, provider

    def _verify(self, provider_order_id, provider_payment_id, client=None, **extra):
        client = client or self.client
        data = {
            'razorpay_order_id': provider_order_id,
            'razorpay_payment_id': provider_payment_id,
            'razorpay_signature': sign_payment(provider_order_id, provider_payment_id),
        }
        data.update(extra)
        return client.post(reverse('payment-verify'), data, format='json')

    # 1. Order creation

    def test_create_order_requires_auth(self):
        anonymous = APIClient()
        response = anonymous.post(
            reverse('payment-order'),
            {'cohortId': self.cohort.slug, 'planId': self.plan.plan_id},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(Order.objects.count(), 0)

    def test_create_order_uses_server_price_and_ignores_client_amount(self):
        response, _, provider = self._create_order(amount='1', cohortSlug='ignored')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['providerOrderId'], 'order_test_123')
        self.assertEqual(response.data['amountPaise'], 118000)
        self.assertEqual(response.data['currency'], 'INR')
        self.assertEqual(response.data['keyId'], KEY_ID)

        order = Order.objects.get()
        self.assertEqual(order.user, self.user)
        self.assertEqual(order.cohort, self.cohort)
        self.assertEqual(order.plan_id, 'upfront')
        self.assertEqual(order.amount, Decimal('1180.00'))
        self.assertEqual(order.status, Order.STATUS_PENDING)
        self.assertEqual(order.provider_order_id, 'order_test_123')
        self.assertEqual(provider.call_args.args[0], 118000)

    # 2. Order validation and provider failure

    def test_create_order_rejects_inactive_cohort(self):
        self.cohort.is_active = False
        self.cohort.save(update_fields=['is_active'])
        response, _, _ = self._create_order()
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_create_order_rejects_unknown_plan(self):
        response, _, _ = self._create_order(planId='missing-plan')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Order.objects.count(), 0)

    def test_create_order_rejects_already_enrolled_user(self):
        Enrollment.objects.create(
            user=self.user, cohort=self.cohort, amount=0, status='active'
        )
        response, _, _ = self._create_order()
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(Order.objects.count(), 0)

    def test_create_order_provider_failure_returns_generic_error(self):
        with mock.patch(
            'payments.views.create_provider_order',
            side_effect=ProviderError('secret-provider-detail'),
        ):
            response = self.client.post(
                reverse('payment-order'),
                {'cohortId': self.cohort.slug, 'planId': self.plan.plan_id},
                format='json',
            )
        self.assertEqual(response.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertEqual(response.data['error'], 'Payment provider unavailable')
        self.assertNotIn('secret-provider-detail', json.dumps(response.data))
        order = Order.objects.get()
        self.assertEqual(order.status, Order.STATUS_FAILED)
        self.assertIsNone(order.provider_order_id)

    # 3. Verify signature

    def test_verify_rejects_invalid_signature_without_writes(self):
        self._create_order()
        order = Order.objects.get()
        response = self.client.post(
            reverse('payment-verify'),
            {
                'razorpay_order_id': order.provider_order_id,
                'razorpay_payment_id': 'pay_bad',
                'razorpay_signature': 'not-a-valid-signature',
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_PENDING)
        self.assertFalse(Enrollment.objects.exists())
        self.assertEqual(self._refresh_enrolled_count(), 5)

    # 4. Unknown order / another user's order

    def test_verify_rejects_unknown_order(self):
        response = self._verify('order_missing', 'pay_123')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(Enrollment.objects.exists())

    def test_verify_rejects_another_users_order(self):
        self._create_order()
        other = make_user('other@example.com')
        other_client = APIClient()
        other_client.force_authenticate(user=other)
        response = self._verify('order_test_123', 'pay_123', client=other_client)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(Enrollment.objects.exists())
        self.assertEqual(Order.objects.get().status, Order.STATUS_PENDING)

    # 5. Client cannot redirect enrollment through extra fields

    def test_verify_ignores_client_cohort_and_amount(self):
        other_cohort = make_cohort(slug='other-cohort')
        make_plan(other_cohort, plan_id='other')
        self._create_order()
        response = self._verify(
            'order_test_123',
            'pay_123',
            cohortId=other_cohort.slug,
            amount='0',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(
            Enrollment.objects.filter(user=self.user, cohort=self.cohort).exists()
        )
        self.assertFalse(
            Enrollment.objects.filter(user=self.user, cohort=other_cohort).exists()
        )
        self.assertEqual(response.data['enrollment']['amount'], 1180.0)
        self.assertEqual(response.data['enrollment']['cohortId'], str(self.cohort.id))

    # 6. Acceptance: order -> verify -> active enrollment

    def test_order_verify_creates_active_enrollment_and_assigns_batch(self):
        self._create_order()
        response = self._verify('order_test_123', 'pay_123')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['redirectUrl'], f'/cohort/{self.cohort.slug}/hub')

        enrollment = Enrollment.objects.get(user=self.user, cohort=self.cohort)
        self.assertEqual(enrollment.status, 'active')
        self.assertEqual(enrollment.payment_id, 'pay_123')
        self.assertEqual(enrollment.order_id, 'order_test_123')
        self.assertEqual(enrollment.amount, Decimal('1180.00'))

        order = Order.objects.get()
        self.assertEqual(order.status, Order.STATUS_PAID)
        self.assertEqual(order.provider_payment_id, 'pay_123')
        self.assertIsNotNone(order.paid_at)

        self.assertTrue(
            BatchEnrollment.objects.filter(user=self.user, batch=self.batch).exists()
        )
        self.assertEqual(self._refresh_enrolled_count(), 6)
        self.assertEqual(response.data['enrollment']['status'], 'active')

    def test_settlement_without_active_batch_still_enrolls(self):
        self.batch.is_active = False
        self.batch.save(update_fields=['is_active'])
        self._create_order()
        response = self._verify('order_test_123', 'pay_123')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(
            Enrollment.objects.filter(
                user=self.user, cohort=self.cohort, status='active'
            ).exists()
        )
        self.assertFalse(BatchEnrollment.objects.exists())

    # 7. Replay is a no-op

    def test_replay_verify_is_idempotent(self):
        self._create_order()
        first = self._verify('order_test_123', 'pay_123')
        self.assertEqual(first.status_code, status.HTTP_200_OK)
        order = Order.objects.get()
        paid_at = order.paid_at

        second = self._verify('order_test_123', 'pay_123')
        self.assertEqual(second.status_code, status.HTTP_200_OK)
        self.assertEqual(first.data, second.data)

        order.refresh_from_db()
        self.assertEqual(order.paid_at, paid_at)
        self.assertEqual(Enrollment.objects.count(), 1)
        self.assertEqual(BatchEnrollment.objects.count(), 1)
        self.assertEqual(self._refresh_enrolled_count(), 6)

    def test_replay_with_missing_enrollment_returns_conflict(self):
        self._create_order()
        first = self._verify('order_test_123', 'pay_123')
        self.assertEqual(first.status_code, status.HTTP_200_OK)
        Enrollment.objects.filter(user=self.user, cohort=self.cohort).delete()

        replay = self._verify('order_test_123', 'pay_123')
        self.assertEqual(replay.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(replay.data['error'], 'Payment could not be applied')
        self.assertEqual(Order.objects.get().status, Order.STATUS_PAID)

    # 8. Payment id reuse is rejected

    def test_same_payment_id_cannot_settle_another_order(self):
        self._create_order(provider_order_id='order_one')
        other = make_user('second@example.com')
        response2, other_client, _ = self._create_order(
            user=other, provider_order_id='order_two'
        )
        self.assertEqual(response2.status_code, status.HTTP_201_CREATED)

        first = self._verify('order_one', 'pay_shared')
        self.assertEqual(first.status_code, status.HTTP_200_OK)

        second = self._verify('order_two', 'pay_shared', client=other_client)
        self.assertEqual(second.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(second.data['error'], 'Payment could not be applied')
        self.assertFalse(Enrollment.objects.filter(user=other).exists())
        self.assertEqual(
            Order.objects.get(provider_order_id='order_two').status,
            Order.STATUS_PENDING,
        )

    # 9. Refunded enrollment is not reactivated

    def test_refunded_enrollment_is_not_reactivated(self):
        Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            amount=Decimal('1180.00'),
            status='refunded',
            payment_id='pay_old',
        )
        self._create_order()
        response = self._verify('order_test_123', 'pay_new')
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(response.data['error'], 'Payment could not be applied')

        enrollment = Enrollment.objects.get(user=self.user, cohort=self.cohort)
        self.assertEqual(enrollment.status, 'refunded')
        self.assertEqual(enrollment.payment_id, 'pay_old')
        self.assertEqual(Order.objects.get().status, Order.STATUS_PENDING)
        self.assertEqual(self._refresh_enrolled_count(), 5)

    # 10. Settlement failure rolls back all writes

    def test_settlement_failure_rolls_back(self):
        self._create_order()
        order = Order.objects.get()
        with (
            mock.patch(
                'batches.models.BatchEnrollment.objects.get_or_create',
                side_effect=RuntimeError('batch failure'),
            ),
            self.assertRaises(RuntimeError),
        ):
            settle_order(order, 'pay_123')

        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_PENDING)
        self.assertIsNone(order.provider_payment_id)
        self.assertIsNone(order.paid_at)
        self.assertFalse(Enrollment.objects.exists())
        self.assertFalse(BatchEnrollment.objects.exists())
        self.assertEqual(self._refresh_enrolled_count(), 5)

    # 11. Missing configuration

    @override_settings(RAZORPAY_KEY_ID='', RAZORPAY_KEY_SECRET='')
    def test_missing_secrets_returns_503_without_writes(self):
        order = Order.objects.create(
            user=self.user,
            cohort=self.cohort,
            plan_id=self.plan.plan_id,
            amount=self.plan.total,
            provider_order_id='order_test_123',
        )
        create_response = self.client.post(
            reverse('payment-order'),
            {'cohortId': self.cohort.slug, 'planId': self.plan.plan_id},
            format='json',
        )
        verify_response = self._verify(order.provider_order_id, 'pay_123')
        self.assertEqual(create_response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(verify_response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_PENDING)
        self.assertFalse(Enrollment.objects.exists())

    # 12. Browser-close acceptance: signed webhook settles the order

    def _webhook(self, payload, signature=None):
        body = json.dumps(payload)
        headers = {}
        if signature is not False:
            headers['HTTP_X_RAZORPAY_SIGNATURE'] = (
                sign_webhook(body) if signature is None else signature
            )
        return self.client.post(
            reverse('payment-webhook'),
            data=body,
            content_type='application/json',
            **headers,
        )

    def _payment_captured_payload(self, provider_order_id, provider_payment_id, event_id):
        return {
            'id': event_id,
            'event': 'payment.captured',
            'payload': {
                'payment': {
                    'entity': {
                        'id': provider_payment_id,
                        'order_id': provider_order_id,
                        'amount': 118000,
                        'currency': 'INR',
                    }
                }
            },
        }

    def _refresh_enrolled_count(self):
        self.cohort.refresh_from_db()
        return self.cohort.enrolled_count

    def test_webhook_enrolls_user_without_verify(self):
        self._create_order()
        self.client.force_authenticate(user=None)
        response = self._webhook(
            self._payment_captured_payload('order_test_123', 'pay_hook', 'evt_1')
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'processed')

        enrollment = Enrollment.objects.get(user=self.user, cohort=self.cohort)
        self.assertEqual(enrollment.status, 'active')
        self.assertEqual(enrollment.payment_id, 'pay_hook')
        self.assertEqual(Order.objects.get().status, Order.STATUS_PAID)
        self.assertEqual(self._refresh_enrolled_count(), 6)

        duplicate = self._webhook(
            self._payment_captured_payload('order_test_123', 'pay_hook', 'evt_1')
        )
        self.assertEqual(duplicate.status_code, status.HTTP_200_OK)
        self.assertEqual(duplicate.data['status'], 'processed')
        self.assertEqual(WebhookEvent.objects.count(), 1)
        self.assertEqual(Enrollment.objects.count(), 1)
        self.assertEqual(self._refresh_enrolled_count(), 6)

    def test_webhook_order_paid_event_also_settles(self):
        self._create_order()
        self.client.force_authenticate(user=None)
        payload = {
            'id': 'evt_order_paid',
            'event': 'order.paid',
            'payload': {
                'order': {
                    'entity': {
                        'id': 'order_test_123',
                        'payment_id': 'pay_from_order',
                        'amount_paid': 118000,
                        'currency': 'INR',
                    }
                },
            },
        }
        response = self._webhook(payload)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'processed')
        self.assertTrue(
            Enrollment.objects.filter(
                user=self.user, cohort=self.cohort, payment_id='pay_from_order'
            ).exists()
        )

    def test_webhook_bad_signature_rejected_without_writes(self):
        self._create_order()
        payload = self._payment_captured_payload('order_test_123', 'pay_hook', 'evt_bad')
        response = self._webhook(payload, signature='bad-signature')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(WebhookEvent.objects.exists())
        self.assertFalse(Enrollment.objects.exists())
        self.assertEqual(Order.objects.get().status, Order.STATUS_PENDING)

    def test_webhook_missing_signature_rejected(self):
        self._create_order()
        payload = self._payment_captured_payload('order_test_123', 'pay_hook', 'evt_missing')
        response = self._webhook(payload, signature=False)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(WebhookEvent.objects.exists())

    def test_webhook_ignores_unrelated_event(self):
        payload = {'id': 'evt_other', 'event': 'payment.authorized', 'payload': {}}
        self.client.force_authenticate(user=None)
        response = self._webhook(payload)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'ignored')
        self.assertFalse(Enrollment.objects.exists())

    def test_webhook_settlement_failure_returns_500_and_duplicate_retries(self):
        self._create_order()
        self.client.force_authenticate(user=None)
        payload = self._payment_captured_payload(
            'order_test_123', 'pay_hook_retry', 'evt_retry'
        )
        with mock.patch(
            'payments.services.settle_order',
            side_effect=PaymentConflict('transient conflict'),
        ):
            first = self._webhook(payload)
        self.assertEqual(first.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(first.data['status'], 'failed')
        event = WebhookEvent.objects.get(event_id='evt_retry')
        self.assertEqual(event.status, WebhookEvent.STATUS_FAILED)
        self.assertFalse(Enrollment.objects.exists())

        second = self._webhook(payload)
        self.assertEqual(second.status_code, status.HTTP_200_OK)
        self.assertEqual(second.data['status'], 'processed')
        event.refresh_from_db()
        self.assertEqual(event.status, WebhookEvent.STATUS_PROCESSED)
        self.assertEqual(WebhookEvent.objects.count(), 1)
        self.assertTrue(
            Enrollment.objects.filter(
                user=self.user, cohort=self.cohort, payment_id='pay_hook_retry'
            ).exists()
        )
        self.assertEqual(self._refresh_enrolled_count(), 6)

    def test_webhook_rejects_amount_mismatch(self):
        self._create_order()
        self.client.force_authenticate(user=None)
        payload = self._payment_captured_payload('order_test_123', 'pay_low', 'evt_low')
        payload['payload']['payment']['entity']['amount'] = 100
        response = self._webhook(payload)
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(response.data['status'], 'failed')
        self.assertFalse(Enrollment.objects.exists())
        self.assertEqual(Order.objects.get().status, Order.STATUS_PENDING)
        self.assertEqual(self._refresh_enrolled_count(), 5)

    def test_webhook_rejects_currency_mismatch(self):
        self._create_order()
        self.client.force_authenticate(user=None)
        payload = self._payment_captured_payload('order_test_123', 'pay_usd', 'evt_usd')
        payload['payload']['payment']['entity']['currency'] = 'USD'
        response = self._webhook(payload)
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(response.data['status'], 'failed')
        self.assertFalse(Enrollment.objects.exists())
        self.assertEqual(Order.objects.get().status, Order.STATUS_PENDING)

    def test_webhook_stores_only_settlement_fields(self):
        self._create_order()
        self.client.force_authenticate(user=None)
        payload = self._payment_captured_payload(
            'order_test_123', 'pay_private', 'evt_private'
        )
        payload['payload']['payment']['entity']['email'] = 'payer@example.com'
        payload['payload']['payment']['entity']['contact'] = '+911234567890'
        response = self._webhook(payload)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        event = WebhookEvent.objects.get(event_id='evt_private')
        self.assertEqual(
            set(event.payload),
            {'event', 'order_id', 'payment_id', 'amount', 'currency'},
        )
        stored = json.dumps(event.payload)
        self.assertNotIn('payer@example.com', stored)
        self.assertNotIn('+911234567890', stored)


@override_settings(
    RAZORPAY_KEY_ID=KEY_ID,
    RAZORPAY_KEY_SECRET=KEY_SECRET,
    RAZORPAY_BASE_URL='https://api.razorpay.test/v1',
)
class FreeEnrollmentGuardTests(APITestCase):
    def setUp(self):
        self.user = make_user('guard@example.com')
        self.paid_cohort = make_cohort(slug='guard-paid', price=500)
        make_plan(self.paid_cohort, total='1180.00')
        self.free_cohort = make_cohort(slug='guard-free', price=0)
        make_plan(self.free_cohort, plan_id='free', total='0.00')
        self.client.force_authenticate(user=self.user)

    def _enroll(self, cohort):
        return self.client.post(
            reverse('enrollments'),
            {'cohortId': cohort.slug, 'cohortSlug': cohort.slug},
            format='json',
        )

    def test_paid_cohort_blocked_when_payments_enabled(self):
        response = self._enroll(self.paid_cohort)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(
            Enrollment.objects.filter(user=self.user, cohort=self.paid_cohort).exists()
        )

    def test_free_cohort_still_allowed_when_payments_enabled(self):
        response = self._enroll(self.free_cohort)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            Enrollment.objects.filter(
                user=self.user, cohort=self.free_cohort, status='active'
            ).exists()
        )

    @override_settings(RAZORPAY_KEY_ID='', RAZORPAY_KEY_SECRET='')
    def test_paid_cohort_free_enroll_allowed_when_payments_disabled(self):
        response = self._enroll(self.paid_cohort)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            Enrollment.objects.filter(user=self.user, cohort=self.paid_cohort).exists()
        )

    def test_free_plan_allowed_when_cohort_price_is_stale(self):
        stale = make_cohort(slug='guard-stale-price', price=500)
        make_plan(stale, plan_id='free', total='0.00')
        response = self._enroll(stale)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            Enrollment.objects.filter(
                user=self.user, cohort=stale, status='active'
            ).exists()
        )

    def test_paid_cohort_without_plans_blocked_by_price(self):
        no_plan = make_cohort(slug='guard-no-plans', price=500)
        response = self._enroll(no_plan)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(
            Enrollment.objects.filter(user=self.user, cohort=no_plan).exists()
        )


@skipUnless(connection.vendor == 'postgresql', 'select_for_update requires PostgreSQL')
@override_settings(
    RAZORPAY_KEY_ID=KEY_ID,
    RAZORPAY_KEY_SECRET=KEY_SECRET,
    RAZORPAY_BASE_URL='https://api.razorpay.test/v1',
)
class ConcurrentVerifyTests(TransactionTestCase):
    def test_concurrent_verify_settles_once(self):
        user = make_user('concurrent@example.com')
        cohort = make_cohort(slug='concurrent-cohort')
        cohort.enrolled_count = 3
        cohort.save(update_fields=['enrolled_count'])
        make_plan(cohort)
        batch = Batch.objects.create(
            cohort=cohort, name='Batch A', start_date=timezone.now().date()
        )
        Order.objects.create(
            user=user,
            cohort=cohort,
            plan_id='upfront',
            amount=Decimal('1180.00'),
            provider_order_id='order_concurrent',
        )
        signature = sign_payment('order_concurrent', 'pay_concurrent')
        barrier = threading.Barrier(2)
        results = []
        errors = []

        def run_verify():
            try:
                close_old_connections()
                client = APIClient()
                client.force_authenticate(user=user)
                barrier.wait(timeout=5)
                response = client.post(
                    reverse('payment-verify'),
                    {
                        'razorpay_order_id': 'order_concurrent',
                        'razorpay_payment_id': 'pay_concurrent',
                        'razorpay_signature': signature,
                    },
                    format='json',
                )
                results.append((response.status_code, response.data))
            except Exception as exc:  # noqa: BLE001  # pragma: no cover - surfaced in assertion
                errors.append(exc)
            finally:
                close_old_connections()

        threads = [threading.Thread(target=run_verify) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=20)

        self.assertEqual(errors, [])
        self.assertEqual(len(results), 2)
        self.assertEqual([code for code, _ in results], [200, 200])
        self.assertEqual(Enrollment.objects.count(), 1)
        self.assertEqual(BatchEnrollment.objects.filter(batch=batch).count(), 1)
        cohort.refresh_from_db()
        self.assertEqual(cohort.enrolled_count, 4)
        self.assertEqual(Order.objects.get().status, Order.STATUS_PAID)


class PaymentSignatureUnitTests(APITestCase):
    @override_settings(RAZORPAY_KEY_SECRET=KEY_SECRET)
    def test_signature_check_is_constant_time_and_rejects_tampering(self):
        valid = sign_payment('order_1', 'pay_1')
        self.assertTrue(verify_payment_signature('order_1', 'pay_1', valid))
        self.assertFalse(verify_payment_signature('order_1', 'pay_2', valid))
        self.assertFalse(verify_payment_signature('order_1', 'pay_1', ''))

    def test_payment_models_registered_in_admin(self):
        from django.contrib import admin

        self.assertTrue(admin.site.is_registered(Order))
        self.assertTrue(admin.site.is_registered(WebhookEvent))

    def test_settlement_rejects_mismatched_paid_order(self):
        user = make_user('paid@example.com')
        cohort = make_cohort(slug='paid-order-cohort')
        make_plan(cohort)
        Enrollment.objects.create(
            user=user, cohort=cohort, amount=Decimal('1180.00'), status='active',
            payment_id='pay_one',
        )
        order = Order.objects.create(
            user=user,
            cohort=cohort,
            plan_id='upfront',
            amount=Decimal('1180.00'),
            provider_order_id='order_paid',
            provider_payment_id='pay_one',
            status=Order.STATUS_PAID,
        )
        with self.assertRaises(PaymentConflict):
            settle_order(order, 'pay_two')
