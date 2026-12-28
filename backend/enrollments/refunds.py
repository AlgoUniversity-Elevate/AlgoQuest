# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Refund policy evaluation, Razorpay integration and approve/reject logic."""
import logging
from dataclasses import dataclass
from decimal import Decimal

import requests
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from analytics import events, track
from cohorts.models import Cohort
from .models import Refund

logger = logging.getLogger(__name__)

RAZORPAY_API = 'https://api.razorpay.com/v1'


class RefundError(Exception):
    """Raised when a refund cannot be requested or processed."""

    def __init__(self, message, code='refund_error', http_status=400):
        super().__init__(message)
        self.code = code
        self.http_status = http_status


@dataclass
class Eligibility:
    eligible: bool
    reason: str
    progress_percent: float
    days_left: int


def course_progress_percent(user, cohort):
    """Percent of the user's visible published lessons that are completed."""
    from progress.models import LessonProgress
    from progress.views import _modules_for_user

    lesson_ids = [
        lesson.id
        for module in _modules_for_user(cohort, user)
        for lesson in module.lessons.all()
        if lesson.is_published
    ]
    if not lesson_ids:
        return 0.0
    done = LessonProgress.objects.filter(
        user=user, completed=True, lesson_id__in=lesson_ids
    ).count()
    return round(done / len(lesson_ids) * 100, 1)


def check_eligibility(enrollment, now=None):
    """Apply the cohort's refund policy (window AND progress) to an enrollment."""
    now = now or timezone.now()
    cohort = enrollment.cohort
    progress = course_progress_percent(enrollment.user, cohort)
    window = cohort.refund_window_days
    elapsed = (now - enrollment.enrolled_at).days
    days_left = max(window - elapsed, 0)

    def result(ok, reason):
        return Eligibility(ok, reason, progress, days_left)

    if enrollment.status == 'refunded':
        return result(False, 'This enrollment has already been refunded.')
    if enrollment.status not in ('active', 'completed'):
        return result(False, 'Only active enrollments can be refunded.')
    if enrollment.amount <= 0:
        return result(False, 'This enrollment has no payment to refund.')
    if enrollment.refunds.filter(status='pending').exists():
        return result(False, 'A refund request is already pending for this enrollment.')
    if window <= 0:
        return result(False, 'Refunds are not available for this cohort.')
    if now > enrollment.enrolled_at + timezone.timedelta(days=window):
        return result(False, f'The {window}-day refund window has passed.')
    if progress >= cohort.refund_max_progress_percent:
        return result(
            False,
            f'Refunds are only available below {cohort.refund_max_progress_percent}% progress.',
        )
    return result(True, 'Eligible for a refund.')


def request_refund(enrollment, reason='', request=None):
    eligibility = check_eligibility(enrollment)
    if not eligibility.eligible:
        raise RefundError(eligibility.reason, code='not_eligible')
    refund = Refund.objects.create(
        enrollment=enrollment,
        user=enrollment.user,
        reason=(reason or '').strip()[:2000],
        amount=enrollment.amount,
        progress_percent=eligibility.progress_percent,
    )
    track(
        events.REFUND_REQUESTED,
        user=enrollment.user,
        request=request,
        properties={'refund_id': refund.id, 'cohort_slug': enrollment.cohort.slug},
    )
    return refund


def razorpay_refund(payment_id, amount, refund_id):
    """Issue a full refund for a Razorpay payment. Returns Razorpay's refund id."""
    key_id = settings.RAZORPAY_KEY_ID
    key_secret = settings.RAZORPAY_KEY_SECRET
    if not key_id or not key_secret:
        raise RefundError('Razorpay is not configured.', code='razorpay_not_configured', http_status=503)
    try:
        resp = requests.post(
            f'{RAZORPAY_API}/payments/{payment_id}/refund',
            auth=(key_id, key_secret),
            json={
                'amount': int((Decimal(amount) * 100).to_integral_value()),  # paise
                'speed': 'normal',
                'notes': {'refund_request_id': str(refund_id)},
            },
            timeout=20,
        )
    except requests.RequestException as exc:
        logger.exception('Razorpay refund request failed')
        raise RefundError(f'Could not reach Razorpay: {exc}', code='razorpay_unreachable', http_status=502)
    data = {}
    try:
        data = resp.json()
    except ValueError:
        pass
    if resp.status_code >= 400:
        msg = (data.get('error') or {}).get('description') or f'HTTP {resp.status_code}'
        raise RefundError(f'Razorpay rejected the refund: {msg}', code='razorpay_error', http_status=502)
    return data.get('id', '')


def _send_email(refund, subject, body):
    try:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [refund.user.email], fail_silently=False)
    except Exception:  # never fail a refund because the email failed
        logger.exception('Failed to send refund email for refund %s', refund.pk)


def approve_refund(refund_id, admin_user, note='', request=None):
    """Approve a pending refund: call Razorpay, revoke access, record the audit trail."""
    try:
        with transaction.atomic():
            refund = Refund.objects.select_for_update().select_related(
                'enrollment__cohort', 'user'
            ).get(pk=refund_id)
            if refund.status != 'pending':
                raise RefundError('This refund request has already been handled.', code='already_handled', http_status=409)
            enrollment = refund.enrollment

            # Money first: if Razorpay fails the whole transaction rolls back, so access is
            # untouched and the request stays pending (retryable).
            if enrollment.payment_id:
                refund.razorpay_refund_id = razorpay_refund(
                    enrollment.payment_id, refund.amount, refund.pk
                )

            refund.status = 'approved'
            refund.reviewed_by = admin_user
            refund.reviewed_at = timezone.now()
            refund.admin_note = note
            refund.failure_reason = ''
            refund.save()

            enrollment.status = 'refunded'
            enrollment.save(update_fields=['status'])
            Cohort.objects.filter(pk=enrollment.cohort_id, enrolled_count__gt=0).update(
                enrolled_count=F('enrolled_count') - 1
            )
    except RefundError as exc:
        if exc.code.startswith('razorpay'):
            # Recorded outside the rolled-back transaction so admins can see why it failed.
            Refund.objects.filter(pk=refund_id).update(failure_reason=str(exc))
            track(events.REFUND_FAILED, user=admin_user, request=request,
                  properties={'refund_id': refund_id, 'error': exc.code})
        raise

    track(events.REFUND_APPROVED, user=refund.user, request=request,
          properties={'refund_id': refund.pk, 'cohort_slug': enrollment.cohort.slug,
                      'approved_by': admin_user.pk})
    _send_email(
        refund,
        f'Your refund for {enrollment.cohort.name} has been approved',
        f'Hi,\n\nYour refund of {refund.amount} for "{enrollment.cohort.name}" has been approved '
        f'and your access to the course has been removed. The amount will reach your original '
        f'payment method in 5-7 business days.\n\nAlgoQuest',
    )
    return refund


def reject_refund(refund_id, admin_user, note='', request=None):
    with transaction.atomic():
        refund = Refund.objects.select_for_update().select_related(
            'enrollment__cohort', 'user'
        ).get(pk=refund_id)
        if refund.status != 'pending':
            raise RefundError('This refund request has already been handled.', code='already_handled', http_status=409)
        refund.status = 'rejected'
        refund.reviewed_by = admin_user
        refund.reviewed_at = timezone.now()
        refund.admin_note = note
        refund.save()
    track(events.REFUND_REJECTED, user=refund.user, request=request,
          properties={'refund_id': refund.pk, 'rejected_by': admin_user.pk})
    _send_email(
        refund,
        f'Update on your refund request for {refund.enrollment.cohort.name}',
        'Hi,\n\nWe reviewed your refund request and are unable to approve it.'
        + (f'\n\nNote from our team: {note}' if note else '')
        + '\n\nAlgoQuest',
    )
    return refund
