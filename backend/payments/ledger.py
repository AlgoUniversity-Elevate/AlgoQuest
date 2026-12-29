# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Idempotent service helpers for posting and querying the payments ledger."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone

from .models import LedgerEntry, Payment, Refund


def _zero():
    return Decimal('0.00')


def record_payment_captured(payment, *, occurred_at=None, description=None, created_by=None, metadata=None):
    """Post a CREDIT ledger entry for a captured payment (idempotent).

    Returns ``(entry, created)``. Raises ``ValidationError`` if the payment
    is not captured or has a zero amount.
    """
    if payment.status not in (
        Payment.Status.CAPTURED,
        Payment.Status.PARTIALLY_REFUNDED,
        Payment.Status.REFUNDED,
    ):
        raise ValidationError('Only captured (or subsequently refunded) payments can be posted to the ledger.')
    if payment.amount <= _zero():
        raise ValidationError('Cannot post a zero-amount payment to the ledger.')

    ref = payment.razorpay_payment_id or str(payment.id)[:8]
    idempotency_key = f'payment_captured:{payment.pk}'
    defaults = {
        'entry_type': LedgerEntry.EntryType.PAYMENT_CAPTURED,
        'direction': LedgerEntry.Direction.CREDIT,
        'amount': payment.amount,
        'currency': payment.currency,
        'order': payment.order,
        'payment': payment,
        'user': payment.user,
        'cohort': payment.cohort,
        'description': description or f'Payment captured ({ref})',
        'metadata': metadata or {},
        'created_by': created_by,
        'occurred_at': occurred_at or payment.captured_at or timezone.now(),
    }
    with transaction.atomic():
        return LedgerEntry.objects.get_or_create(
            idempotency_key=idempotency_key,
            defaults=defaults,
        )


def record_refund_processed(refund, *, occurred_at=None, description=None, created_by=None, metadata=None):
    """Post a DEBIT ledger entry for a processed refund (idempotent).

    Returns ``(entry, created)``. Raises ``ValidationError`` if the refund
    is not in ``processed`` status.
    """
    if refund.status != Refund.Status.PROCESSED:
        raise ValidationError('Only processed refunds can be posted to the ledger.')

    payment = refund.payment
    ref = refund.razorpay_refund_id or str(refund.id)[:8]
    idempotency_key = f'refund_processed:{refund.pk}'
    defaults = {
        'entry_type': LedgerEntry.EntryType.REFUND_PROCESSED,
        'direction': LedgerEntry.Direction.DEBIT,
        'amount': refund.amount,
        'currency': refund.currency,
        'order': payment.order,
        'payment': payment,
        'refund': refund,
        'user': payment.user,
        'cohort': payment.cohort,
        'description': description or f'Refund processed ({ref})',
        'metadata': metadata or {},
        'created_by': created_by,
        'occurred_at': occurred_at or refund.processed_at or timezone.now(),
    }
    with transaction.atomic():
        return LedgerEntry.objects.get_or_create(
            idempotency_key=idempotency_key,
            defaults=defaults,
        )


def record_adjustment(
    *,
    direction,
    amount,
    description,
    idempotency_key,
    currency='INR',
    order=None,
    payment=None,
    refund=None,
    user=None,
    cohort=None,
    metadata=None,
    created_by=None,
    occurred_at=None,
):
    """Post an explicit compensating/manual adjustment entry (idempotent)."""
    if direction not in (LedgerEntry.Direction.CREDIT, LedgerEntry.Direction.DEBIT):
        raise ValidationError(f'Invalid direction: {direction!r}')
    if amount <= _zero():
        raise ValidationError('Adjustment amount must be positive.')
    if not description or not description.strip():
        raise ValidationError('Adjustment description is required.')

    defaults = {
        'entry_type': LedgerEntry.EntryType.ADJUSTMENT,
        'direction': direction,
        'amount': amount,
        'currency': currency,
        'order': order,
        'payment': payment,
        'refund': refund,
        'user': user,
        'cohort': cohort,
        'description': description.strip(),
        'metadata': metadata or {},
        'created_by': created_by,
        'occurred_at': occurred_at or timezone.now(),
    }
    with transaction.atomic():
        return LedgerEntry.objects.get_or_create(
            idempotency_key=idempotency_key,
            defaults=defaults,
        )


def net_revenue(*, cohort=None, currency='INR', start=None, end=None):
    """Return net revenue (credits minus debits) for the filtered ledger scope."""
    qs = LedgerEntry.objects.filter(currency=currency.upper())
    if cohort is not None:
        qs = qs.filter(cohort=cohort)
    if start is not None:
        qs = qs.filter(occurred_at__gte=start)
    if end is not None:
        qs = qs.filter(occurred_at__lte=end)

    agg = qs.aggregate(
        credits=Sum('amount', filter=Q(direction=LedgerEntry.Direction.CREDIT)),
        debits=Sum('amount', filter=Q(direction=LedgerEntry.Direction.DEBIT)),
    )
    credits = agg['credits'] if agg['credits'] is not None else _zero()
    debits = agg['debits'] if agg['debits'] is not None else _zero()
    return credits - debits
