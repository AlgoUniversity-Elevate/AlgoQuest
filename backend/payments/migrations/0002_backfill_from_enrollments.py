# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Backfill Order, Payment, and LedgerEntry rows from existing active enrollments.

Scope & safety rules:
* Processes ``active`` and ``completed`` enrollments where ``amount > 0`` or a
  non-empty ``payment_id`` / ``order_id`` is present. Free self-enrollments
  (``amount == 0`` with no gateway IDs) and negative amounts are skipped.
* ``refunded`` enrollments are intentionally skipped because original refund
  amounts and Razorpay refund IDs are not stored on ``Enrollment``; those
  should be reconciled directly from Razorpay.
* Duplicate ``razorpay_payment_id`` values never produce duplicate ``Payment``
  rows (preserving the one-row-per-charge invariant).
* Historical ``enrolled_at`` timestamps are preserved via ``QuerySet.update()``
  after creation so date filters and revenue reports stay accurate.
* Fully idempotent on re-run and cleanly reversible via ``reverse_backfill``.
"""
from decimal import Decimal

from django.conf import settings
from django.db import migrations


def _clean_id(value):
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def backfill_from_enrollments(apps, schema_editor):
    Enrollment = apps.get_model('enrollments', 'Enrollment')
    Order = apps.get_model('payments', 'Order')
    Payment = apps.get_model('payments', 'Payment')
    LedgerEntry = apps.get_model('payments', 'LedgerEntry')

    qs = (
        Enrollment.objects.filter(status__in=('active', 'completed'))
        .select_related('user', 'cohort')
        .order_by('enrolled_at', 'pk')
    )

    for enrollment in qs.iterator(chunk_size=500):
        raw_payment_id = _clean_id(enrollment.payment_id)
        raw_order_id = _clean_id(enrollment.order_id)
        amount = enrollment.amount if enrollment.amount is not None else Decimal('0.00')

        if amount < Decimal('0.00'):
            continue
        if amount == Decimal('0.00') and not raw_payment_id and not raw_order_id:
            continue

        # Never create a second Payment row for the same Razorpay payment ID.
        if raw_payment_id:
            existing_payment = Payment.objects.filter(razorpay_payment_id=raw_payment_id).first()
            if existing_payment is not None:
                continue

        # Idempotent order resolution.
        order = Order.objects.filter(enrollment_id=enrollment.pk, source='backfill').first()
        if order is None:
            notes = {'backfilled_enrollment_id': enrollment.pk}
            order_rzp_id = raw_order_id
            if order_rzp_id:
                existing_order = Order.objects.filter(razorpay_order_id=order_rzp_id).first()
                if existing_order is not None:
                    # Avoid hijacking another enrollment's order; keep the raw ID for audit.
                    if existing_order.enrollment_id in (None, enrollment.pk):
                        order = existing_order
                    else:
                        notes['original_razorpay_order_id'] = order_rzp_id
                        order_rzp_id = None

            if order is None:
                order = Order.objects.create(
                    user_id=enrollment.user_id,
                    user_email=enrollment.user.email or '',
                    cohort_id=enrollment.cohort_id,
                    enrollment_id=enrollment.pk,
                    razorpay_order_id=order_rzp_id,
                    amount=amount,
                    currency='INR',
                    status='paid',
                    source='backfill',
                    notes=notes,
                )
                Order.objects.filter(pk=order.pk).update(created_at=enrollment.enrolled_at)

        payment = Payment.objects.filter(order_id=order.pk, source='backfill').first()
        if payment is None:
            payment = Payment.objects.create(
                order_id=order.pk,
                user_id=enrollment.user_id,
                payer_email=enrollment.user.email or '',
                cohort_id=enrollment.cohort_id,
                razorpay_payment_id=raw_payment_id,
                razorpay_order_id=raw_order_id or '',
                signature_verified=False,
                method='backfill',
                amount=amount,
                currency='INR',
                status='captured',
                source='backfill',
                captured_at=enrollment.enrolled_at,
            )
            Payment.objects.filter(pk=payment.pk).update(created_at=enrollment.enrolled_at)

        if amount > Decimal('0.00'):
            idempotency_key = f'payment_captured:{payment.pk}'
            if not LedgerEntry.objects.filter(idempotency_key=idempotency_key).exists():
                ref = raw_payment_id or f'enrollment:{enrollment.pk}'
                entry = LedgerEntry.objects.create(
                    entry_type='payment_captured',
                    direction='credit',
                    amount=amount,
                    currency='INR',
                    order_id=order.pk,
                    payment_id=payment.pk,
                    user_id=enrollment.user_id,
                    cohort_id=enrollment.cohort_id,
                    description=f'Backfilled from enrollment #{enrollment.pk} ({ref})',
                    idempotency_key=idempotency_key,
                    metadata={
                        'source': 'backfill',
                        'enrollment_id': enrollment.pk,
                    },
                    occurred_at=enrollment.enrolled_at,
                )
                LedgerEntry.objects.filter(pk=entry.pk).update(created_at=enrollment.enrolled_at)


def reverse_backfill(apps, schema_editor):
    Order = apps.get_model('payments', 'Order')
    Payment = apps.get_model('payments', 'Payment')
    LedgerEntry = apps.get_model('payments', 'LedgerEntry')

    backfill_payment_ids = list(
        Payment.objects.filter(source='backfill').values_list('pk', flat=True)
    )
    # Delete dependent ledger entries first because FKs use PROTECT.
    LedgerEntry.objects.filter(payment_id__in=backfill_payment_ids).delete()
    Payment.objects.filter(pk__in=backfill_payment_ids).delete()
    Order.objects.filter(source='backfill').delete()


class Migration(migrations.Migration):

    dependencies = [
        ('payments', '0001_initial'),
        ('enrollments', '0002_initial'),
        ('cohorts', '0009_add_hero_video_url'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunPython(backfill_from_enrollments, reverse_backfill),
    ]
