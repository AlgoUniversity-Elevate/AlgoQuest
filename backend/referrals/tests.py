# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.test import APITestCase

from cohorts.models import Cohort
from enrollments.models import Enrollment
from referrals.models import ReferralAttribution, ReferralCode, RewardLedgerEntry
from referrals.services import (
    DEFAULT_REFERRAL_REWARD_AMOUNT,
    attribute_referral,
    credit_referral_for_paid_enrollment,
    get_or_create_referral_code,
)

User = get_user_model()


def _create_cohort(slug='cohort-ref-test'):
    return Cohort.objects.create(
        name='Referral Test Cohort',
        slug=slug,
        description='Test cohort',
        color='from-blue-500 to-indigo-600',
        image='https://example.com/cohort.png',
        duration='8 weeks',
        level='Intermediate',
        start_date='2026-01-01',
        price=Decimal('4999.00'),
        original_price=Decimal('9999.00'),
    )


class ReferralServiceAndModelTests(APITestCase):
    def setUp(self):
        self.referrer = User.objects.create_user(
            username='referrer@example.com',
            email='referrer@example.com',
            password='password123',
        )
        self.referred = User.objects.create_user(
            username='referred@example.com',
            email='referred@example.com',
            password='password123',
        )
        self.cohort = _create_cohort()

    def test_get_or_create_referral_code_is_idempotent(self):
        first = get_or_create_referral_code(self.referrer)
        second = get_or_create_referral_code(self.referrer)
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(len(first.code), 8)

    def test_attribute_referral_valid_and_case_insensitive(self):
        code_obj = get_or_create_referral_code(self.referrer)
        attribution, error = attribute_referral(self.referred, f'  {code_obj.code.lower()}  ')
        self.assertIsNone(error)
        self.assertIsNotNone(attribution)
        self.assertEqual(attribution.referrer, self.referrer)
        self.assertEqual(attribution.referred_user, self.referred)
        self.assertEqual(attribution.code_used, code_obj.code)
        self.assertEqual(attribution.status, 'attributed')

    def test_attribute_referral_empty_invalid_and_duplicate(self):
        attribution, error = attribute_referral(self.referred, '   ')
        self.assertIsNone(attribution)
        self.assertIsNone(error)

        attribution, error = attribute_referral(self.referred, 'NOPE9999')
        self.assertIsNone(attribution)
        self.assertEqual(error, 'invalid_code')

        code_obj = get_or_create_referral_code(self.referrer)
        attribute_referral(self.referred, code_obj.code)
        second_attr, second_err = attribute_referral(self.referred, code_obj.code)
        self.assertIsNone(second_attr)
        self.assertEqual(second_err, 'already_attributed')

    def test_self_referral_is_blocked(self):
        code_obj = get_or_create_referral_code(self.referrer)
        attribution, error = attribute_referral(self.referrer, code_obj.code)
        self.assertIsNone(attribution)
        self.assertEqual(error, 'self_referral')
        self.assertFalse(ReferralAttribution.objects.filter(referred_user=self.referrer).exists())

    def test_paid_enrollment_credits_referrer_idempotently(self):
        code_obj = get_or_create_referral_code(self.referrer)
        attribution, _ = attribute_referral(self.referred, code_obj.code)

        enrollment = Enrollment.objects.create(
            user=self.referred,
            cohort=self.cohort,
            amount=Decimal('4999.00'),
            status='active',
        )

        # Signal already credited once; calling service again must be a no-op.
        second_call = credit_referral_for_paid_enrollment(enrollment)
        self.assertIsNone(second_call)

        self.assertEqual(RewardLedgerEntry.objects.filter(referrer=self.referrer).count(), 1)
        entry = RewardLedgerEntry.objects.get(attribution=attribution)
        self.assertEqual(entry.amount, DEFAULT_REFERRAL_REWARD_AMOUNT)
        self.assertEqual(entry.enrollment, enrollment)
        self.assertEqual(entry.status, 'credited')

        attribution.refresh_from_db()
        self.assertEqual(attribution.status, 'converted')
        self.assertIsNotNone(attribution.converted_at)

    def test_free_oss_and_pending_enrollments_do_not_credit_rewards(self):
        code_obj = get_or_create_referral_code(self.referrer)
        attribution, _ = attribute_referral(self.referred, code_obj.code)

        # Current OSS self-enroll path creates amount=0 enrollments.
        free_enrollment = Enrollment.objects.create(
            user=self.referred,
            cohort=self.cohort,
            amount=Decimal('0.00'),
            status='active',
        )
        self.assertIsNone(credit_referral_for_paid_enrollment(free_enrollment))
        self.assertEqual(RewardLedgerEntry.objects.count(), 0)

        cohort_two = _create_cohort(slug='cohort-ref-pending')
        pending_paid = Enrollment.objects.create(
            user=self.referred,
            cohort=cohort_two,
            amount=Decimal('4999.00'),
            status='pending',
        )
        self.assertIsNone(credit_referral_for_paid_enrollment(pending_paid))
        self.assertEqual(RewardLedgerEntry.objects.count(), 0)

        attribution.refresh_from_db()
        self.assertEqual(attribution.status, 'attributed')

    def test_reward_ledger_enforces_one_entry_per_attribution(self):
        code_obj = get_or_create_referral_code(self.referrer)
        attribution, _ = attribute_referral(self.referred, code_obj.code)
        # Create pending enrollment first so signal does not auto-credit.
        enrollment = Enrollment.objects.create(
            user=self.referred,
            cohort=self.cohort,
            amount=Decimal('4999.00'),
            status='pending',
        )
        RewardLedgerEntry.objects.create(
            referrer=self.referrer,
            attribution=attribution,
            enrollment=enrollment,
            amount=Decimal('500.00'),
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                RewardLedgerEntry.objects.create(
                    referrer=self.referrer,
                    attribution=attribution,
                    enrollment=enrollment,
                    amount=Decimal('500.00'),
                )


class ReferralAPITests(APITestCase):
    def setUp(self):
        self.referrer = User.objects.create_user(
            username='api-referrer@example.com',
            email='api-referrer@example.com',
            password='password123',
        )

    def test_me_endpoint_requires_authentication(self):
        response = self.client.get('/api/referrals/me/')
        self.assertIn(response.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))

    def test_me_endpoint_returns_code_link_stats_and_ledger(self):
        self.client.force_authenticate(user=self.referrer)
        response = self.client.get('/api/referrals/me/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertIn('code', data)
        self.assertTrue(data['referral_link'].endswith(f"/signup?ref={data['code']}"))
        self.assertEqual(data['stats']['total_referrals'], 0)
        self.assertEqual(data['stats']['converted_referrals'], 0)
        self.assertEqual(data['stats']['total_rewards_credited'], '0')
        self.assertEqual(data['referrals'], [])
        self.assertEqual(data['ledger'], [])
        self.assertTrue(ReferralCode.objects.filter(user=self.referrer, code=data['code']).exists())

    def test_signup_with_referral_code_in_body_and_query_param(self):
        code_obj = get_or_create_referral_code(self.referrer)

        res_body = self.client.post(
            '/api/auth/signup',
            {
                'name': 'Referred Body',
                'email': 'ref-body@example.com',
                'phone': '9876543210',
                'password': 'password123',
                'device_uuid': '11111111-1111-1111-1111-111111111111',
                'referral_code': code_obj.code,
            },
            format='json',
        )
        self.assertEqual(res_body.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            ReferralAttribution.objects.filter(
                referrer=self.referrer,
                referred_user__email='ref-body@example.com',
                code_used=code_obj.code,
                status='attributed',
            ).exists()
        )

        res_query = self.client.post(
            f'/api/auth/signup?ref={code_obj.code}',
            {
                'name': 'Referred Query',
                'email': 'ref-query@example.com',
                'phone': '9876543211',
                'password': 'password123',
                'device_uuid': '22222222-2222-2222-2222-222222222222',
            },
            format='json',
        )
        self.assertEqual(res_query.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            ReferralAttribution.objects.filter(
                referrer=self.referrer,
                referred_user__email='ref-query@example.com',
                code_used=code_obj.code,
                status='attributed',
            ).exists()
        )
