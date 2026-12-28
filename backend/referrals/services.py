# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from decimal import Decimal

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from analytics import events, track

from .models import ReferralAttribution, ReferralCode, RewardLedgerEntry

DEFAULT_REFERRAL_REWARD_AMOUNT = Decimal(getattr(settings, 'REFERRAL_REWARD_AMOUNT', '500.00'))


def get_or_create_referral_code(user):
    """Return a student's referral code, creating one if it does not exist."""
    code_obj, _ = ReferralCode.objects.get_or_create(user=user)
    return code_obj


def attribute_referral(referred_user, raw_code, request=None):
    """Attribute a referral code to a newly signed-up user with basic abuse checks.
    Returns (attribution_or_none, error_reason_or_none)."""
    code = (raw_code or '').strip().upper()
    if not code:
        return None, None

    if ReferralAttribution.objects.filter(referred_user=referred_user).exists():
        return None, 'already_attributed'

    code_obj = ReferralCode.objects.select_related('user').filter(code=code).first()
    if code_obj is None:
        return None, 'invalid_code'

    if code_obj.user_id == referred_user.id:
        track(
            events.REFERRAL_ABUSE_BLOCKED,
            user=referred_user,
            request=request,
            properties={'reason': 'self_referral', 'code': code},
        )
        return None, 'self_referral'

    attribution = ReferralAttribution.objects.create(
        referred_user=referred_user,
        referrer=code_obj.user,
        code_used=code,
        status='attributed',
    )
    track(
        events.REFERRAL_CODE_ATTRIBUTED,
        user=referred_user,
        request=request,
        properties={'referrer_id': code_obj.user_id, 'code': code},
    )
    return attribution, None


def credit_referral_for_paid_enrollment(enrollment, reward_amount=None):
    """Credit the referrer exact once when a referred user completes a paid enrollment.
    Only applies when ``enrollment.amount > 0`` (and status is 'active' or 'completed');
    the current OSS self-enroll path creates ``amount=0`` enrollments and does not
    trigger rewards. Safe to call multiple times or from retried webhooks/saves."""
    if enrollment.amount <= 0 or enrollment.status not in ('active', 'completed'):
        return None

    with transaction.atomic():
        attribution = (
            ReferralAttribution.objects.select_for_update()
            .filter(referred_user=enrollment.user, status='attributed')
            .first()
        )
        if attribution is None:
            return None

        if attribution.referrer_id == enrollment.user_id:
            attribution.status = 'blocked'
            attribution.abuse_reason = 'self_referral'
            attribution.save(update_fields=['status', 'abuse_reason'])
            return None

        amount = reward_amount if reward_amount is not None else DEFAULT_REFERRAL_REWARD_AMOUNT
        try:
            entry = RewardLedgerEntry.objects.create(
                referrer=attribution.referrer,
                attribution=attribution,
                enrollment=enrollment,
                amount=amount,
            )
        except IntegrityError:
            return None

        attribution.status = 'converted'
        attribution.converted_at = timezone.now()
        attribution.save(update_fields=['status', 'converted_at'])

        track(
            events.REFERRAL_REWARD_CREDITED,
            user=attribution.referrer,
            properties={
                'referred_user_id': enrollment.user_id,
                'enrollment_id': enrollment.id,
                'amount': str(amount),
            },
        )
        return entry
