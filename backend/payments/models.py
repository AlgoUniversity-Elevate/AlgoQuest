# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Payment, order, refund, webhook event, and append-only ledger models.

Design notes
------------
* External Razorpay IDs (``razorpay_order_id``, ``razorpay_payment_id``,
  ``razorpay_refund_id``) are nullable ``unique=True`` fields. Blank strings are
  normalized to ``None`` in ``save()`` so both PostgreSQL and SQLite allow
  multiple unissued/legacy records without violating uniqueness while strictly
  enforcing that every real Razorpay charge maps to at most one row.
* Financial amounts are stored as ``DecimalField(max_digits=12, decimal_places=2)``
  to match ``Enrollment.amount`` / ``Cohort.price`` / ``PricingPlan.total`` and
  avoid floating-point rounding bugs. ``amount_paise`` converts safely via
  ``Decimal`` quantization.
* Foreign keys from financial records to ``User``, ``Cohort``, ``Order``, and
  ``Payment`` use ``PROTECT`` so accounting history can never be cascade-deleted.
* ``LedgerEntry`` is strictly append-only (updates and deletes are rejected).
  Partial unique constraints guarantee at most one ``payment_captured`` entry
  per payment and one ``refund_processed`` entry per refund.
"""
import uuid
from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q, Sum
from django.utils import timezone


def _normalize_optional_id(value):
    """Store empty/whitespace-only external IDs as NULL for unique constraints."""
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _to_paise(amount):
    """Convert a major-unit Decimal amount (e.g. INR) to integer minor units."""
    if amount is None:
        return 0
    return int((Decimal(amount) * Decimal('100')).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


class Order(models.Model):
    """Represents a checkout intent / invoiceable order for a cohort."""

    class Status(models.TextChoices):
        CREATED = 'created', 'Created'
        ATTEMPTED = 'attempted', 'Attempted'
        PAID = 'paid', 'Paid'
        FAILED = 'failed', 'Failed'
        CANCELLED = 'cancelled', 'Cancelled'
        PARTIALLY_REFUNDED = 'partially_refunded', 'Partially Refunded'
        REFUNDED = 'refunded', 'Refunded'

    class Source(models.TextChoices):
        CHECKOUT = 'checkout', 'Checkout'
        BACKFILL = 'backfill', 'Enrollment Backfill'
        MANUAL = 'manual', 'Manual'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='payment_orders',
    )
    user_email = models.EmailField(
        blank=True,
        db_index=True,
        help_text='Email snapshot captured at order creation for reconciliation and support.',
    )
    cohort = models.ForeignKey(
        'cohorts.Cohort',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='payment_orders',
    )
    pricing_plan = models.ForeignKey(
        'cohorts.PricingPlan',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='payment_orders',
    )
    enrollment = models.ForeignKey(
        'enrollments.Enrollment',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='payment_orders',
    )
    razorpay_order_id = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True,
        help_text='Razorpay order ID (order_xxx). Unique when present.',
    )
    receipt = models.CharField(max_length=100, blank=True, db_index=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default='INR')
    status = models.CharField(
        max_length=24,
        choices=Status.choices,
        default=Status.CREATED,
        db_index=True,
    )
    source = models.CharField(
        max_length=24,
        choices=Source.choices,
        default=Source.CHECKOUT,
        db_index=True,
    )
    notes = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'payment_orders'
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gte=0),
                name='payment_order_amount_non_negative',
            ),
        ]
        indexes = [
            models.Index(fields=['status', 'created_at'], name='pay_order_status_created_idx'),
            models.Index(fields=['cohort', 'status'], name='pay_order_cohort_status_idx'),
            models.Index(fields=['user', 'created_at'], name='pay_order_user_created_idx'),
        ]

    def __str__(self):
        label = self.razorpay_order_id or str(self.id)[:8]
        return f"Order {label} ({self.currency} {self.amount} - {self.status})"

    @property
    def amount_paise(self):
        return _to_paise(self.amount)

    def save(self, *args, **kwargs):
        self.razorpay_order_id = _normalize_optional_id(self.razorpay_order_id)
        if not self.user_email and self.user_id:
            self.user_email = self.user.email or ''
        self.currency = (self.currency or 'INR').upper()
        super().save(*args, **kwargs)


class Payment(models.Model):
    """Represents a single charge attempt/capture against an Order."""

    class Status(models.TextChoices):
        CREATED = 'created', 'Created'
        AUTHORIZED = 'authorized', 'Authorized'
        CAPTURED = 'captured', 'Captured'
        FAILED = 'failed', 'Failed'
        PARTIALLY_REFUNDED = 'partially_refunded', 'Partially Refunded'
        REFUNDED = 'refunded', 'Refunded'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(
        Order,
        on_delete=models.PROTECT,
        related_name='payments',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='payments',
    )
    payer_email = models.EmailField(
        blank=True,
        db_index=True,
        help_text='Email snapshot of the payer for fast admin search and support.',
    )
    cohort = models.ForeignKey(
        'cohorts.Cohort',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='payments',
    )
    razorpay_payment_id = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True,
        help_text='Razorpay payment ID (pay_xxx). Guarantees one row per gateway charge.',
    )
    razorpay_order_id = models.CharField(
        max_length=100,
        blank=True,
        db_index=True,
        help_text='Denormalized Razorpay order ID (order_xxx) for reconciliation lookups.',
    )
    signature_verified = models.BooleanField(default=False)
    method = models.CharField(max_length=32, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default='INR')
    fee = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    tax = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    status = models.CharField(
        max_length=24,
        choices=Status.choices,
        default=Status.CREATED,
        db_index=True,
    )
    source = models.CharField(
        max_length=24,
        choices=Order.Source.choices,
        default=Order.Source.CHECKOUT,
        db_index=True,
    )
    captured_at = models.DateTimeField(null=True, blank=True, db_index=True)
    error_code = models.CharField(max_length=64, blank=True)
    error_description = models.TextField(blank=True)
    raw_payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'payments'
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gte=0),
                name='payment_amount_non_negative',
            ),
            models.CheckConstraint(
                condition=Q(fee__gte=0),
                name='payment_fee_non_negative',
            ),
            models.CheckConstraint(
                condition=Q(tax__gte=0),
                name='payment_tax_non_negative',
            ),
            models.UniqueConstraint(
                fields=['order'],
                condition=Q(source='backfill'),
                name='uniq_backfill_payment_per_order',
            ),
        ]
        indexes = [
            models.Index(fields=['status', 'created_at'], name='payment_status_created_idx'),
            models.Index(fields=['cohort', 'status'], name='payment_cohort_status_idx'),
            models.Index(fields=['payer_email', 'status'], name='payment_email_status_idx'),
        ]

    def __str__(self):
        label = self.razorpay_payment_id or str(self.id)[:8]
        return f"Payment {label} ({self.currency} {self.amount} - {self.status})"

    @property
    def amount_paise(self):
        return _to_paise(self.amount)

    @property
    def total_refunded(self):
        total = self.refunds.filter(status=Refund.Status.PROCESSED).aggregate(
            total=Sum('amount')
        )['total']
        return total if total is not None else Decimal('0.00')

    @property
    def refundable_amount(self):
        remaining = self.amount - self.total_refunded
        return remaining if remaining > Decimal('0.00') else Decimal('0.00')

    def save(self, *args, **kwargs):
        self.razorpay_payment_id = _normalize_optional_id(self.razorpay_payment_id)
        if not self.razorpay_order_id and self.order_id and self.order.razorpay_order_id:
            self.razorpay_order_id = self.order.razorpay_order_id
        if not self.user_id and self.order_id and self.order.user_id:
            self.user_id = self.order.user_id
        if not self.cohort_id and self.order_id and self.order.cohort_id:
            self.cohort_id = self.order.cohort_id
        if not self.payer_email and self.user_id:
            self.payer_email = self.user.email or ''
        if not self.payer_email and self.order_id:
            self.payer_email = self.order.user_email or ''
        self.currency = (self.currency or 'INR').upper()
        super().save(*args, **kwargs)


class Refund(models.Model):
    """Represents a full or partial refund issued against a Payment."""

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        PROCESSED = 'processed', 'Processed'
        FAILED = 'failed', 'Failed'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    payment = models.ForeignKey(
        Payment,
        on_delete=models.PROTECT,
        related_name='refunds',
    )
    razorpay_refund_id = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True,
        help_text='Razorpay refund ID (rfnd_xxx). Unique when present.',
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default='INR')
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    reason = models.TextField(blank=True)
    initiated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='initiated_refunds',
    )
    processed_at = models.DateTimeField(null=True, blank=True)
    raw_payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'payment_refunds'
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name='refund_amount_positive',
            ),
        ]
        indexes = [
            models.Index(fields=['status', 'created_at'], name='pay_refund_status_created_idx'),
            models.Index(fields=['payment', 'status'], name='pay_refund_payment_status_idx'),
        ]

    def __str__(self):
        label = self.razorpay_refund_id or str(self.id)[:8]
        return f"Refund {label} ({self.currency} {self.amount} - {self.status})"

    @property
    def amount_paise(self):
        return _to_paise(self.amount)

    def clean(self):
        super().clean()
        if not self.payment_id:
            return
        if self.currency and self.payment.currency and self.currency.upper() != self.payment.currency.upper():
            raise ValidationError({'currency': 'Refund currency must match payment currency.'})
        if self.status != self.Status.FAILED and self.amount is not None:
            existing = (
                Refund.objects.filter(
                    payment_id=self.payment_id,
                    status__in=(self.Status.PENDING, self.Status.PROCESSED),
                )
                .exclude(pk=self.pk)
                .aggregate(total=Sum('amount'))['total']
                or Decimal('0.00')
            )
            if existing + self.amount > self.payment.amount:
                raise ValidationError(
                    {'amount': 'Total pending and processed refunds cannot exceed the payment amount.'}
                )

    def save(self, *args, **kwargs):
        self.razorpay_refund_id = _normalize_optional_id(self.razorpay_refund_id)
        if not self.currency and self.payment_id:
            self.currency = self.payment.currency
        self.currency = (self.currency or 'INR').upper()
        super().save(*args, **kwargs)


class WebhookEvent(models.Model):
    """Idempotent audit log of incoming payment-provider webhook events."""

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        PROCESSED = 'processed', 'Processed'
        IGNORED = 'ignored', 'Ignored'
        FAILED = 'failed', 'Failed'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    provider = models.CharField(max_length=32, default='razorpay')
    event_id = models.CharField(
        max_length=100,
        unique=True,
        help_text='Provider webhook event ID (e.g. x-razorpay-event-id) for idempotency.',
    )
    event_type = models.CharField(max_length=100, db_index=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    signature_verified = models.BooleanField(default=False)
    order = models.ForeignKey(
        Order,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='webhook_events',
    )
    payment = models.ForeignKey(
        Payment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='webhook_events',
    )
    refund = models.ForeignKey(
        Refund,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='webhook_events',
    )
    payload = models.JSONField(default=dict)
    error_message = models.TextField(blank=True)
    received_at = models.DateTimeField(auto_now_add=True, db_index=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'payment_webhook_events'
        ordering = ['-received_at']
        indexes = [
            models.Index(fields=['event_type', 'status'], name='pay_wh_type_status_idx'),
            models.Index(fields=['status', 'received_at'], name='pay_wh_status_received_idx'),
        ]

    def __str__(self):
        return f"{self.provider}:{self.event_type} ({self.event_id} - {self.status})"


class LedgerEntry(models.Model):
    """Immutable, append-only financial ledger entry.

    Positive ``amount`` combined with ``direction`` (``credit`` = inflow,
    ``debit`` = outflow) gives an unambiguous, auditable record of every
    money-moving event. Corrections must be recorded as reversing adjustment
    entries rather than mutating or deleting history.
    """

    class EntryType(models.TextChoices):
        PAYMENT_CAPTURED = 'payment_captured', 'Payment Captured'
        REFUND_PROCESSED = 'refund_processed', 'Refund Processed'
        ADJUSTMENT = 'adjustment', 'Manual Adjustment'

    class Direction(models.TextChoices):
        CREDIT = 'credit', 'Credit'
        DEBIT = 'debit', 'Debit'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    entry_type = models.CharField(max_length=32, choices=EntryType.choices, db_index=True)
    direction = models.CharField(max_length=10, choices=Direction.choices, db_index=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default='INR')
    order = models.ForeignKey(
        Order,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='ledger_entries',
    )
    payment = models.ForeignKey(
        Payment,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='ledger_entries',
    )
    refund = models.ForeignKey(
        Refund,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='ledger_entries',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='ledger_entries',
    )
    cohort = models.ForeignKey(
        'cohorts.Cohort',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='ledger_entries',
    )
    description = models.CharField(max_length=255)
    idempotency_key = models.CharField(max_length=128, unique=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_ledger_entries',
    )
    occurred_at = models.DateTimeField(default=timezone.now, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'payment_ledger_entries'
        ordering = ['-occurred_at', '-created_at']
        verbose_name = 'Ledger Entry'
        verbose_name_plural = 'Ledger Entries'
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name='ledger_entry_amount_positive',
            ),
            models.UniqueConstraint(
                fields=['payment', 'entry_type'],
                condition=Q(payment__isnull=False, entry_type='payment_captured'),
                name='uniq_ledger_payment_captured',
            ),
            models.UniqueConstraint(
                fields=['refund', 'entry_type'],
                condition=Q(refund__isnull=False, entry_type='refund_processed'),
                name='uniq_ledger_refund_processed',
            ),
        ]
        indexes = [
            models.Index(fields=['entry_type', 'occurred_at'], name='pay_ledger_type_occ_idx'),
            models.Index(fields=['cohort', 'occurred_at'], name='pay_ledger_cohort_occ_idx'),
            models.Index(fields=['direction', 'currency'], name='pay_ledger_dir_curr_idx'),
        ]

    def __str__(self):
        sign = '+' if self.direction == self.Direction.CREDIT else '-'
        return f"{sign}{self.currency} {self.amount} [{self.entry_type}] ({self.description})"

    @property
    def signed_amount(self):
        if self.direction == self.Direction.CREDIT:
            return self.amount
        return -self.amount

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError('Ledger entries are immutable and cannot be modified.')
        self.currency = (self.currency or 'INR').upper()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError('Ledger entries are immutable and cannot be deleted.')
