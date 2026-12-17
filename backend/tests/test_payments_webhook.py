# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import hashlib
import hmac
import json
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from cohorts.models import Cohort
from enrollments.models import Enrollment
from payments.models import WebhookEvent

User = get_user_model()

TEST_WEBHOOK_SECRET = 'whsec_test_secret_123456'


def sign_payload(raw_body: bytes, secret: str = TEST_WEBHOOK_SECRET) -> str:
    return hmac.new(
        secret.encode('utf-8'),
        raw_body,
        hashlib.sha256,
    ).hexdigest()


def make_cohort(slug='webhook-cohort'):
    return Cohort.objects.create(
        name='System Design Bootcamp',
        slug=slug,
        description='Master system design',
        color='from-blue-500 to-indigo-500',
        image='https://example.com/sd.png',
        duration='8 weeks',
        level='Intermediate',
        start_date='2026-05-01',
        price=Decimal('500.00'),
        original_price=Decimal('1000.00'),
        is_active=True,
    )


@override_settings(
    RAZORPAY_WEBHOOK_SECRET=TEST_WEBHOOK_SECRET,
    RAZORPAY_WEBHOOK_FAILURE_ALERT_THRESHOLD=3,
    PAYMENT_ADMIN_EMAILS=['ops@example.com'],
)
class RazorpayWebhookTests(APITestCase):
    WEBHOOK_URL = '/api/payments/webhook'

    def setUp(self):
        self.cohort = make_cohort()
        self.user = User.objects.create_user(
            username='buyer@example.com',
            email='buyer@example.com',
            password='TestPassword123!',
        )

    def _post_webhook(
        self,
        payload_dict,
        *,
        event_id='evt_default_1',
        signature=None,
        raw_bytes=None,
        url=None,
        extra_headers=None,
    ):
        if raw_bytes is None:
            raw_bytes = json.dumps(payload_dict).encode('utf-8')
        if signature is None:
            signature = sign_payload(raw_bytes)
        headers = {}
        if signature != '':
            headers['HTTP_X_RAZORPAY_SIGNATURE'] = signature
        if event_id is not None:
            headers['HTTP_X_RAZORPAY_EVENT_ID'] = event_id
        if extra_headers:
            headers.update(extra_headers)
        return self.client.post(
            url or self.WEBHOOK_URL,
            data=raw_bytes,
            content_type='application/json',
            **headers,
        )

    def test_bad_signature_returns_400_and_processes_nothing(self):
        enrollment = Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            order_id='order_bad_sig',
            amount=Decimal('500.00'),
            status='pending',
        )
        payload = {
            'event': 'payment.captured',
            'payload': {
                'payment': {
                    'entity': {
                        'id': 'pay_bad_sig',
                        'order_id': 'order_bad_sig',
                        'amount': 50000,
                    }
                }
            },
        }
        res = self._post_webhook(payload, event_id='evt_bad_sig', signature='wrong_signature')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(WebhookEvent.objects.count(), 0)
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.status, 'pending')
        self.cohort.refresh_from_db()
        self.assertEqual(self.cohort.enrolled_count, 0)

    def test_missing_signature_returns_400(self):
        payload = {'event': 'payment.captured', 'payload': {}}
        res = self._post_webhook(payload, event_id='evt_missing_sig', signature='')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(WebhookEvent.objects.count(), 0)

    @override_settings(RAZORPAY_WEBHOOK_SECRET='')
    def test_unconfigured_secret_returns_503(self):
        payload = {'event': 'payment.captured', 'payload': {}}
        res = self._post_webhook(payload, event_id='evt_no_secret', signature='anything')
        self.assertEqual(res.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(WebhookEvent.objects.count(), 0)

    def test_raw_body_signature_verification_and_trailing_slash_and_stale_auth(self):
        # Non-canonical formatting (whitespace + key order) must verify using exact raw wire bytes
        raw_bytes = b'{\n  "payload": {\n    "payment": {\n      "entity": {\n        "notes": {"cohortId": "webhook-cohort", "email": "buyer@example.com"},\n        "amount": 50000,\n        "order_id": "order_raw_1",\n        "id": "pay_raw_1"\n      }\n    }\n  },\n  "event": "payment.captured"\n}'
        res = self._post_webhook(
            None,
            event_id='evt_raw_1',
            raw_bytes=raw_bytes,
            url='/api/payments/webhook/',
            extra_headers={'HTTP_AUTHORIZATION': 'Bearer invalid.jwt.token'},
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(
            Enrollment.objects.filter(
                user=self.user,
                cohort=self.cohort,
                status='active',
                payment_id='pay_raw_1',
                order_id='order_raw_1',
            ).exists()
        )

    def test_payment_captured_activates_pending_enrollment_without_client_verify(self):
        enrollment = Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            order_id='order_cap_1',
            amount=Decimal('0.00'),
            status='pending',
        )
        payload = {
            'event': 'payment.captured',
            'payload': {
                'payment': {
                    'entity': {
                        'id': 'pay_cap_1',
                        'order_id': 'order_cap_1',
                        'amount': 50000,
                        'notes': [],  # Razorpay sometimes serializes empty notes as []
                    }
                }
            },
        }
        res = self._post_webhook(payload, event_id='evt_cap_1')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertFalse(res.data['duplicate'])

        enrollment.refresh_from_db()
        self.assertEqual(enrollment.status, 'active')
        self.assertEqual(enrollment.payment_id, 'pay_cap_1')
        self.assertEqual(enrollment.amount, Decimal('500.00'))

        self.cohort.refresh_from_db()
        self.assertEqual(self.cohort.enrolled_count, 1)

        stored = WebhookEvent.objects.get(event_id='evt_cap_1')
        self.assertEqual(stored.status, WebhookEvent.STATUS_PROCESSED)
        self.assertIsNotNone(stored.processed_at)
        self.assertEqual(stored.payload['event'], 'payment.captured')

    def test_payment_captured_creates_enrollment_from_notes_when_missing(self):
        payload = {
            'event': 'payment.captured',
            'payload': {
                'payment': {
                    'entity': {
                        'id': 'pay_notes_1',
                        'order_id': 'order_notes_1',
                        'amount': 50000,
                        'email': 'buyer@example.com',
                        'notes': {
                            'cohortId': str(self.cohort.id),
                            'paymentPlan': 'upfront',
                        },
                    }
                }
            },
        }
        res = self._post_webhook(payload, event_id='evt_notes_1')
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        enrollment = Enrollment.objects.get(user=self.user, cohort=self.cohort)
        self.assertEqual(enrollment.status, 'active')
        self.assertEqual(enrollment.payment_id, 'pay_notes_1')
        self.assertEqual(enrollment.order_id, 'order_notes_1')
        self.assertEqual(enrollment.amount, Decimal('500.00'))
        self.cohort.refresh_from_db()
        self.assertEqual(self.cohort.enrolled_count, 1)

    def test_order_paid_and_payment_captured_together_do_not_double_count(self):
        Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            order_id='order_both_1',
            amount=Decimal('500.00'),
            status='pending',
        )
        res_order = self._post_webhook(
            {
                'event': 'order.paid',
                'payload': {
                    'order': {
                        'entity': {
                            'id': 'order_both_1',
                            'amount': 50000,
                            'amount_paid': 50000,
                        }
                    }
                },
            },
            event_id='evt_order_paid_1',
        )
        self.assertEqual(res_order.status_code, status.HTTP_200_OK)

        res_payment = self._post_webhook(
            {
                'event': 'payment.captured',
                'payload': {
                    'payment': {
                        'entity': {
                            'id': 'pay_both_1',
                            'order_id': 'order_both_1',
                            'amount': 50000,
                        }
                    }
                },
            },
            event_id='evt_payment_cap_1',
        )
        self.assertEqual(res_payment.status_code, status.HTTP_200_OK)

        enrollment = Enrollment.objects.get(user=self.user, cohort=self.cohort)
        self.assertEqual(enrollment.status, 'active')
        self.assertEqual(enrollment.payment_id, 'pay_both_1')
        self.cohort.refresh_from_db()
        self.assertEqual(self.cohort.enrolled_count, 1)

    def test_duplicate_event_delivery_has_no_side_effects(self):
        payload = {
            'event': 'payment.captured',
            'payload': {
                'payment': {
                    'entity': {
                        'id': 'pay_dup_1',
                        'order_id': 'order_dup_1',
                        'amount': 50000,
                        'notes': {
                            'userId': str(self.user.id),
                            'cohortSlug': self.cohort.slug,
                        },
                    }
                }
            },
        }
        res1 = self._post_webhook(payload, event_id='evt_dup_1')
        self.assertEqual(res1.status_code, status.HTTP_200_OK)
        self.assertFalse(res1.data['duplicate'])

        # Simulate refund or manual state change between deliveries to prove duplicate is a true no-op
        Enrollment.objects.filter(user=self.user, cohort=self.cohort).update(status='completed')

        res2 = self._post_webhook(payload, event_id='evt_dup_1')
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertTrue(res2.data['duplicate'])

        self.assertEqual(WebhookEvent.objects.filter(event_id='evt_dup_1').count(), 1)
        stored = WebhookEvent.objects.get(event_id='evt_dup_1')
        self.assertEqual(stored.attempts, 1)
        enrollment = Enrollment.objects.get(user=self.user, cohort=self.cohort)
        self.assertEqual(enrollment.status, 'completed')
        self.cohort.refresh_from_db()
        self.assertEqual(self.cohort.enrolled_count, 1)

    def test_duplicate_without_event_id_header_dedupes_via_sha256_fallback(self):
        payload = {
            'event': 'payment.captured',
            'payload': {
                'payment': {
                    'entity': {
                        'id': 'pay_no_hdr_1',
                        'order_id': 'order_no_hdr_1',
                        'amount': 50000,
                        'notes': {
                            'email': self.user.email,
                            'cohortSlug': self.cohort.slug,
                        },
                    }
                }
            },
        }
        res1 = self._post_webhook(payload, event_id=None)
        res2 = self._post_webhook(payload, event_id=None)
        self.assertEqual(res1.status_code, status.HTTP_200_OK)
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertTrue(res2.data['duplicate'])
        self.assertEqual(WebhookEvent.objects.count(), 1)
        self.cohort.refresh_from_db()
        self.assertEqual(self.cohort.enrolled_count, 1)

    def test_payment_failed_marks_pending_failed_and_never_downgrades_active(self):
        enrollment = Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            order_id='order_fail_1',
            amount=Decimal('500.00'),
            status='pending',
        )
        res = self._post_webhook(
            {
                'event': 'payment.failed',
                'payload': {
                    'payment': {
                        'entity': {
                            'id': 'pay_fail_1',
                            'order_id': 'order_fail_1',
                            'error_code': 'BAD_REQUEST_ERROR',
                            'error_description': 'Card declined',
                        }
                    }
                },
            },
            event_id='evt_fail_1',
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.status, 'failed')
        self.assertEqual(enrollment.payment_id, 'pay_fail_1')
        self.cohort.refresh_from_db()
        self.assertEqual(self.cohort.enrolled_count, 0)

        # enrollment_check must treat failed enrollment as not enrolled
        self.client.force_authenticate(user=self.user)
        check_res = self.client.get(reverse('enrollment-check'), {'cohortId': self.cohort.slug})
        self.assertEqual(check_res.status_code, status.HTTP_200_OK)
        self.assertFalse(check_res.data['enrolled'])

        # Now activate enrollment via retry payment, then deliver a late payment.failed
        enrollment.status = 'active'
        enrollment.save()
        res_late = self._post_webhook(
            {
                'event': 'payment.failed',
                'payload': {
                    'payment': {
                        'entity': {
                            'id': 'pay_fail_late',
                            'order_id': 'order_fail_1',
                        }
                    }
                },
            },
            event_id='evt_fail_late',
        )
        self.assertEqual(res_late.status_code, status.HTTP_200_OK)
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.status, 'active')

    def test_refund_processed_marks_refunded_and_decrements_count_once(self):
        enrollment = Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            payment_id='pay_ref_1',
            order_id='order_ref_1',
            amount=Decimal('500.00'),
            status='active',
        )
        Cohort.objects.filter(pk=self.cohort.pk).update(enrolled_count=1)

        res1 = self._post_webhook(
            {
                'event': 'refund.processed',
                'payload': {
                    'refund': {
                        'entity': {
                            'id': 'rfnd_1',
                            'payment_id': 'pay_ref_1',
                            'amount': 50000,
                            'status': 'processed',
                        }
                    }
                },
            },
            event_id='evt_ref_1',
        )
        self.assertEqual(res1.status_code, status.HTTP_200_OK)
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.status, 'refunded')
        self.cohort.refresh_from_db()
        self.assertEqual(self.cohort.enrolled_count, 0)

        # A second refund event with a new event_id must not underflow enrolled_count
        res2 = self._post_webhook(
            {
                'event': 'refund.processed',
                'payload': {
                    'refund': {
                        'entity': {
                            'id': 'rfnd_2',
                            'payment_id': 'pay_ref_1',
                            'amount': 50000,
                            'status': 'processed',
                        }
                    }
                },
            },
            event_id='evt_ref_2',
        )
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.cohort.refresh_from_db()
        self.assertEqual(self.cohort.enrolled_count, 0)

        # enrollment_check must treat refunded enrollment as not enrolled
        self.client.force_authenticate(user=self.user)
        check_res = self.client.get(reverse('enrollment-check'), {'cohortId': self.cohort.slug})
        self.assertFalse(check_res.data['enrolled'])

    def test_retry_safety_rollback_and_alert_on_repeated_failures(self):
        enrollment = Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            order_id='order_retry_1',
            amount=Decimal('500.00'),
            status='pending',
        )
        payload = {
            'event': 'payment.captured',
            'payload': {
                'payment': {
                    'entity': {
                        'id': 'pay_retry_1',
                        'order_id': 'order_retry_1',
                        'amount': 50000,
                    }
                }
            },
        }

        def partial_write_then_fail(event):
            Enrollment.objects.filter(pk=enrollment.pk).update(status='active')
            Cohort.objects.filter(pk=self.cohort.pk).update(enrolled_count=99)
            raise RuntimeError('Simulated downstream failure')

        mail.outbox.clear()
        with patch('payments.services.dispatch_webhook_event', side_effect=partial_write_then_fail):
            # Attempt 1: rolled back, no alert yet
            res1 = self._post_webhook(payload, event_id='evt_retry_1')
            self.assertEqual(res1.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
            enrollment.refresh_from_db()
            self.cohort.refresh_from_db()
            self.assertEqual(enrollment.status, 'pending')
            self.assertEqual(self.cohort.enrolled_count, 0)
            self.assertEqual(len(mail.outbox), 0)

            # Attempt 2: still below threshold (3)
            res2 = self._post_webhook(payload, event_id='evt_retry_1')
            self.assertEqual(res2.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
            self.assertEqual(len(mail.outbox), 0)

            # Attempt 3: reaches threshold -> alert email sent once
            res3 = self._post_webhook(payload, event_id='evt_retry_1')
            self.assertEqual(res3.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
            self.assertEqual(len(mail.outbox), 1)
            self.assertIn('evt_retry_1', mail.outbox[0].body)
            self.assertEqual(mail.outbox[0].to, ['ops@example.com'])

            # Attempt 4: already alerted -> no duplicate alert spam
            res4 = self._post_webhook(payload, event_id='evt_retry_1')
            self.assertEqual(res4.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
            self.assertEqual(len(mail.outbox), 1)

        stored = WebhookEvent.objects.get(event_id='evt_retry_1')
        self.assertEqual(stored.status, WebhookEvent.STATUS_FAILED)
        self.assertEqual(stored.attempts, 4)
        self.assertTrue(stored.alert_sent)
        self.assertIsNone(stored.processed_at)
        self.assertIn('RuntimeError: Simulated downstream failure', stored.last_error)

        # Now Razorpay retries without error -> succeeds cleanly and activates once
        res_ok = self._post_webhook(payload, event_id='evt_retry_1')
        self.assertEqual(res_ok.status_code, status.HTTP_200_OK)
        self.assertFalse(res_ok.data['duplicate'])

        stored.refresh_from_db()
        enrollment.refresh_from_db()
        self.cohort.refresh_from_db()
        self.assertEqual(stored.status, WebhookEvent.STATUS_PROCESSED)
        self.assertEqual(stored.attempts, 5)
        self.assertIsNotNone(stored.processed_at)
        self.assertEqual(enrollment.status, 'active')
        self.assertEqual(self.cohort.enrolled_count, 1)

    def test_unhandled_event_is_stored_as_ignored_and_deduped(self):
        payload = {'event': 'payment.authorized', 'payload': {'payment': {'entity': {'id': 'pay_auth_1'}}}}
        res1 = self._post_webhook(payload, event_id='evt_ignored_1')
        res2 = self._post_webhook(payload, event_id='evt_ignored_1')
        self.assertEqual(res1.status_code, status.HTTP_200_OK)
        self.assertEqual(res1.data['status'], 'ignored')
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertTrue(res2.data['duplicate'])

        stored = WebhookEvent.objects.get(event_id='evt_ignored_1')
        self.assertEqual(stored.status, WebhookEvent.STATUS_IGNORED)
        self.assertIsNotNone(stored.processed_at)

    def test_rejects_payment_events_with_invalid_or_missing_amounts(self):
        base_notes = {'email': self.user.email, 'cohortSlug': self.cohort.slug}

        for idx, bad_amount in enumerate([None, 0, -500, 'not-a-number', True]):
            entity = {
                'id': f'pay_bad_amt_{idx}',
                'order_id': f'order_bad_amt_{idx}',
                'notes': base_notes,
            }
            if bad_amount is not None:
                entity['amount'] = bad_amount

            res = self._post_webhook(
                {'event': 'payment.captured', 'payload': {'payment': {'entity': entity}}},
                event_id=f'evt_bad_amt_{idx}',
            )
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertFalse(Enrollment.objects.filter(user=self.user, cohort=self.cohort).exists())
            self.cohort.refresh_from_db()
            self.assertEqual(self.cohort.enrolled_count, 0)

        # Also reject missing amount when a pending enrollment has zero amount
        pending = Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            order_id='order_zero_pending',
            amount=Decimal('0.00'),
            status='pending',
        )
        res_pending = self._post_webhook(
            {
                'event': 'payment.captured',
                'payload': {
                    'payment': {
                        'entity': {
                            'id': 'pay_zero_pending',
                            'order_id': 'order_zero_pending',
                        }
                    }
                },
            },
            event_id='evt_zero_pending',
        )
        self.assertEqual(res_pending.status_code, status.HTTP_400_BAD_REQUEST)
        pending.refresh_from_db()
        self.assertEqual(pending.status, 'pending')

    def test_late_capture_does_not_reactivate_refunded_enrollment(self):
        enrollment = Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            payment_id='pay_late_1',
            order_id='order_late_1',
            amount=Decimal('500.00'),
            refunded_amount=Decimal('500.00'),
            status='refunded',
        )
        res = self._post_webhook(
            {
                'event': 'payment.captured',
                'payload': {
                    'payment': {
                        'entity': {
                            'id': 'pay_late_1',
                            'order_id': 'order_late_1',
                            'amount': 50000,
                        }
                    }
                },
            },
            event_id='evt_late_capture_1',
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['status'], 'ignored')

        enrollment.refresh_from_db()
        self.cohort.refresh_from_db()
        self.assertEqual(enrollment.status, 'refunded')
        self.assertEqual(self.cohort.enrolled_count, 0)

    def test_partial_refund_keeps_enrollment_active_until_fully_refunded(self):
        enrollment = Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            payment_id='pay_part_1',
            order_id='order_part_1',
            amount=Decimal('500.00'),
            status='active',
        )
        Cohort.objects.filter(pk=self.cohort.pk).update(enrolled_count=1)

        # Partial refund #1 (200 of 500) -> stays active, count stays 1
        res1 = self._post_webhook(
            {
                'event': 'refund.processed',
                'payload': {
                    'refund': {
                        'entity': {
                            'id': 'rfnd_part_1',
                            'payment_id': 'pay_part_1',
                            'amount': 20000,
                            'status': 'processed',
                        }
                    },
                    'payment': {
                        'entity': {
                            'id': 'pay_part_1',
                            'order_id': 'order_part_1',
                            'amount': 50000,
                            'amount_refunded': 20000,
                            'status': 'captured',
                        }
                    },
                },
            },
            event_id='evt_part_ref_1',
        )
        self.assertEqual(res1.status_code, status.HTTP_200_OK)
        enrollment.refresh_from_db()
        self.cohort.refresh_from_db()
        self.assertEqual(enrollment.status, 'active')
        self.assertEqual(enrollment.refunded_amount, Decimal('200.00'))
        self.assertEqual(self.cohort.enrolled_count, 1)

        # Partial refund #2 (300 more -> cumulative 500) -> now fully refunded
        res2 = self._post_webhook(
            {
                'event': 'refund.processed',
                'payload': {
                    'refund': {
                        'entity': {
                            'id': 'rfnd_part_2',
                            'payment_id': 'pay_part_1',
                            'amount': 30000,
                            'status': 'processed',
                        }
                    },
                    'payment': {
                        'entity': {
                            'id': 'pay_part_1',
                            'order_id': 'order_part_1',
                            'amount': 50000,
                            'amount_refunded': 50000,
                            'status': 'refunded',
                        }
                    },
                },
            },
            event_id='evt_part_ref_2',
        )
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        enrollment.refresh_from_db()
        self.cohort.refresh_from_db()
        self.assertEqual(enrollment.status, 'refunded')
        self.assertEqual(enrollment.refunded_amount, Decimal('500.00'))
        self.assertEqual(self.cohort.enrolled_count, 0)

    def test_failure_alert_remains_retryable_when_email_delivery_fails(self):
        Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            order_id='order_smtp_1',
            amount=Decimal('500.00'),
            status='pending',
        )
        payload = {
            'event': 'payment.captured',
            'payload': {
                'payment': {
                    'entity': {
                        'id': 'pay_smtp_1',
                        'order_id': 'order_smtp_1',
                        'amount': 50000,
                    }
                }
            },
        }
        mail.outbox.clear()

        with patch('payments.services.dispatch_webhook_event', side_effect=RuntimeError('DB timeout')):
            # Attempts 1 & 2: below threshold
            self._post_webhook(payload, event_id='evt_smtp_retry')
            self._post_webhook(payload, event_id='evt_smtp_retry')

            # Attempt 3: SMTP fails -> alert_sent must remain False
            with patch('payments.services.send_mail', side_effect=RuntimeError('SMTP down')):
                res3 = self._post_webhook(payload, event_id='evt_smtp_retry')
                self.assertEqual(res3.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)

            stored = WebhookEvent.objects.get(event_id='evt_smtp_retry')
            self.assertFalse(stored.alert_sent)
            self.assertEqual(len(mail.outbox), 0)

            # Attempt 4: SMTP recovers -> alert email succeeds and alert_sent becomes True
            res4 = self._post_webhook(payload, event_id='evt_smtp_retry')
            self.assertEqual(res4.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)

            stored.refresh_from_db()
            self.assertTrue(stored.alert_sent)
            self.assertEqual(len(mail.outbox), 1)

            # Attempt 5: already sent -> no duplicate email
            res5 = self._post_webhook(payload, event_id='evt_smtp_retry')
            self.assertEqual(res5.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
            self.assertEqual(len(mail.outbox), 1)

    def test_payment_failed_marks_unsettled_prepayment_enrollment_failed_and_adjusts_count(self):
        # POST /api/enrollments creates an active row with amount=0 and empty payment_id
        enrollment = Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            amount=Decimal('0.00'),
            status='active',
        )
        Cohort.objects.filter(pk=self.cohort.pk).update(enrolled_count=1)

        res = self._post_webhook(
            {
                'event': 'payment.failed',
                'payload': {
                    'payment': {
                        'entity': {
                            'id': 'pay_pre_fail_1',
                            'order_id': 'order_pre_fail_1',
                            'notes': {
                                'email': self.user.email,
                                'cohortSlug': self.cohort.slug,
                            },
                        }
                    }
                },
            },
            event_id='evt_pre_fail_1',
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        enrollment.refresh_from_db()
        self.cohort.refresh_from_db()
        self.assertEqual(enrollment.status, 'failed')
        self.assertEqual(self.cohort.enrolled_count, 0)

    def test_replayed_partial_refund_with_new_event_id_dedupes_by_refund_id(self):
        enrollment = Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            payment_id='pay_ref_dedupe_1',
            order_id='order_ref_dedupe_1',
            amount=Decimal('500.00'),
            status='active',
        )
        Cohort.objects.filter(pk=self.cohort.pk).update(enrolled_count=1)

        partial_payload = {
            'event': 'refund.processed',
            'payload': {
                'refund': {
                    'entity': {
                        'id': 'rfnd_same_id_1',
                        'payment_id': 'pay_ref_dedupe_1',
                        'amount': 20000,
                        'status': 'processed',
                    }
                }
            },
        }
        res1 = self._post_webhook(partial_payload, event_id='evt_ref_dedupe_1')
        res2 = self._post_webhook(partial_payload, event_id='evt_ref_dedupe_2')
        self.assertEqual(res1.status_code, status.HTTP_200_OK)
        self.assertEqual(res2.status_code, status.HTTP_200_OK)

        enrollment.refresh_from_db()
        self.cohort.refresh_from_db()
        self.assertEqual(enrollment.status, 'active')
        self.assertEqual(enrollment.refunded_amount, Decimal('200.00'))
        self.assertEqual(self.cohort.enrolled_count, 1)

    def test_alert_in_progress_prevents_concurrent_duplicate_alerts(self):
        Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            order_id='order_claim_1',
            amount=Decimal('500.00'),
            status='pending',
        )
        payload = {
            'event': 'payment.captured',
            'payload': {
                'payment': {
                    'entity': {
                        'id': 'pay_claim_1',
                        'order_id': 'order_claim_1',
                        'amount': 50000,
                    }
                }
            },
        }
        WebhookEvent.objects.create(
            event_id='evt_claim_1',
            event_type='payment.captured',
            payload=payload,
            status=WebhookEvent.STATUS_FAILED,
            attempts=3,
            alert_sent=False,
            alert_in_progress=True,
        )
        mail.outbox.clear()
        with patch('payments.services.dispatch_webhook_event', side_effect=RuntimeError('Still failing')):
            res = self._post_webhook(payload, event_id='evt_claim_1')
            self.assertEqual(res.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)

        self.assertEqual(len(mail.outbox), 0)
