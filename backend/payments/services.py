# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Payment gateway client, signature checks, and atomic order settlement."""
import hashlib
import hmac
import logging
from decimal import Decimal

import requests
from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone

logger = logging.getLogger(__name__)


class PaymentError(Exception):
    """Base class for payment flow errors."""


class PaymentNotConfigured(PaymentError):
    """Raised when Razorpay credentials are missing."""


class ProviderError(PaymentError):
    """Raised when the payment provider call fails."""


class PaymentConflict(PaymentError):
    """Raised when a payment cannot be applied to the order/enrollment state."""


def get_razorpay_credentials():
    return (
        getattr(settings, 'RAZORPAY_KEY_ID', '') or '',
        getattr(settings, 'RAZORPAY_KEY_SECRET', '') or '',
    )


def payments_enabled():
    key_id, key_secret = get_razorpay_credentials()
    return bool(key_id and key_secret)


def is_paid_cohort(cohort):
    """True when a cohort requires payment.

    Pricing plans are authoritative when present so a stale cohort.price does
    not block a free plan. Falls back to cohort.price only when no plans exist.
    """
    from cohorts.models import PricingPlan

    plan_totals = list(
        PricingPlan.objects.filter(cohort=cohort).values_list('total', flat=True)
    )
    if plan_totals:
        return any(total > 0 for total in plan_totals)
    return Decimal(cohort.price or 0) > 0


def _sign(secret, message):
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()


def create_provider_order(amount_paise, currency, receipt):
    """Create a provider order and return its id. Raises PaymentError on failure."""
    key_id, key_secret = get_razorpay_credentials()
    if not (key_id and key_secret):
        raise PaymentNotConfigured('Razorpay credentials are not configured')

    url = f"{settings.RAZORPAY_BASE_URL.rstrip('/')}/orders"
    try:
        response = requests.post(
            url,
            auth=(key_id, key_secret),
            json={
                'amount': amount_paise,
                'currency': currency,
                'receipt': receipt,
            },
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise ProviderError('Payment provider order creation failed') from exc

    provider_order_id = data.get('id') if isinstance(data, dict) else None
    if not provider_order_id:
        raise ProviderError('Payment provider returned no order id')
    return provider_order_id


def verify_payment_signature(provider_order_id, provider_payment_id, signature):
    """Check the checkout signature (HMAC-SHA256 of "<order_id>|<payment_id>")."""
    _, key_secret = get_razorpay_credentials()
    if not key_secret:
        raise PaymentNotConfigured('Razorpay credentials are not configured')
    if not signature:
        return False
    expected = _sign(key_secret, f"{provider_order_id}|{provider_payment_id}".encode())
    return hmac.compare_digest(expected, signature)


def verify_webhook_signature(raw_body, signature):
    """Check the webhook signature (HMAC-SHA256 of the raw request body)."""
    _, key_secret = get_razorpay_credentials()
    if not key_secret:
        raise PaymentNotConfigured('Razorpay credentials are not configured')
    if not signature:
        return False
    expected = _sign(key_secret, raw_body)
    return hmac.compare_digest(expected, signature)


def _settlement_result(order, enrollment):
    return {
        'enrollment': enrollment,
        'redirectUrl': f"/cohort/{order.cohort.slug}/hub",
    }


def _reuse_existing(existing, provider_payment_id, order):
    """Return (enrollment, newly_activated) for a pre-existing enrollment."""
    if existing.status in ('active', 'completed'):
        if existing.payment_id == provider_payment_id:
            return existing, False
        raise PaymentConflict('Enrollment already exists for another payment')
    if existing.status == 'pending':
        existing.status = 'active'
        existing.amount = order.amount
        existing.payment_id = provider_payment_id
        existing.order_id = order.provider_order_id or ''
        existing.save(update_fields=['status', 'amount', 'payment_id', 'order_id'])
        return existing, True
    # refunded (or unknown): never silently reactivate
    raise PaymentConflict('Enrollment cannot be reactivated automatically')


def settle_order(order, provider_payment_id):
    """
    Atomically mark *order* paid and activate its enrollment.

    Returns {'enrollment': Enrollment, 'redirectUrl': str}. Replaying the same
    payment id for an already-paid order returns the same result with no writes.
    """
    from batches.models import Batch, BatchEnrollment
    from cohorts.models import Cohort
    from enrollments.models import Enrollment
    from payments.models import Order

    if not provider_payment_id:
        raise PaymentConflict('Missing payment identifier')

    with transaction.atomic():
        locked_order = (
            Order.objects.select_for_update()
            .select_related('user', 'cohort')
            .get(pk=order.pk)
        )

        if locked_order.status == Order.STATUS_PAID:
            if locked_order.provider_payment_id != provider_payment_id:
                raise PaymentConflict('Order is already paid with a different payment')
            try:
                enrollment = Enrollment.objects.get(
                    user_id=locked_order.user_id,
                    cohort_id=locked_order.cohort_id,
                )
            except Enrollment.DoesNotExist as exc:
                raise PaymentConflict(
                    'Paid order has no enrollment to return'
                ) from exc
            return _settlement_result(locked_order, enrollment)

        if (
            Order.objects.filter(provider_payment_id=provider_payment_id)
            .exclude(pk=locked_order.pk)
            .exists()
        ):
            raise PaymentConflict('Payment identifier is already used by another order')

        existing = (
            Enrollment.objects.select_for_update()
            .filter(user_id=locked_order.user_id, cohort_id=locked_order.cohort_id)
            .first()
        )
        newly_activated = False

        if existing is None:
            try:
                with transaction.atomic():
                    enrollment = Enrollment.objects.create(
                        user_id=locked_order.user_id,
                        cohort_id=locked_order.cohort_id,
                        amount=locked_order.amount,
                        status='active',
                        payment_id=provider_payment_id,
                        order_id=locked_order.provider_order_id or '',
                    )
                newly_activated = True
            except IntegrityError:
                existing = Enrollment.objects.select_for_update().get(
                    user_id=locked_order.user_id,
                    cohort_id=locked_order.cohort_id,
                )
                enrollment, newly_activated = _reuse_existing(
                    existing, provider_payment_id, locked_order
                )
        else:
            enrollment, newly_activated = _reuse_existing(
                existing, provider_payment_id, locked_order
            )

        if newly_activated:
            batch = (
                Batch.objects.filter(cohort_id=locked_order.cohort_id, is_active=True)
                .order_by('start_date')
                .first()
            )
            if batch is not None:
                BatchEnrollment.objects.get_or_create(
                    user_id=locked_order.user_id,
                    batch=batch,
                )
            Cohort.objects.filter(pk=locked_order.cohort_id).update(
                enrolled_count=F('enrolled_count') + 1
            )

        locked_order.status = Order.STATUS_PAID
        locked_order.provider_payment_id = provider_payment_id
        locked_order.paid_at = timezone.now()
        locked_order.save(update_fields=['status', 'provider_payment_id', 'paid_at'])

    return _settlement_result(locked_order, enrollment)


def _extract_webhook_settlement(payload):
    body = payload.get('payload') or {}
    payment = (body.get('payment') or {}).get('entity') or {}
    order_entity = (body.get('order') or {}).get('entity') or {}
    provider_order_id = payment.get('order_id') or order_entity.get('id')
    provider_payment_id = payment.get('id') or order_entity.get('payment_id')
    amount = payment.get('amount')
    if amount is None:
        amount = order_entity.get('amount_paid')
    if amount is None:
        amount = order_entity.get('amount')
    currency = payment.get('currency') or order_entity.get('currency')
    return provider_order_id, provider_payment_id, amount, currency


def _sanitize_webhook_payload(payload, order_id, payment_id, amount, currency):
    """Keep only settlement fields in the stored event (drop customer PII)."""
    safe = {}
    if payload.get('event'):
        safe['event'] = str(payload['event'])
    if order_id:
        safe['order_id'] = str(order_id)
    if payment_id:
        safe['payment_id'] = str(payment_id)
    if amount is not None:
        safe['amount'] = amount
    if currency:
        safe['currency'] = str(currency)
    return safe


def _validate_webhook_payment(order, amount, currency):
    """Reject webhook payments that do not match the server-priced order."""
    if amount is None:
        raise PaymentConflict('Webhook has no captured amount')
    try:
        captured_paise = int(amount)
    except (TypeError, ValueError) as exc:
        raise PaymentConflict('Webhook amount is invalid') from exc
    expected_paise = int((order.amount * Decimal(100)).to_integral_value())
    if captured_paise != expected_paise:
        raise PaymentConflict('Captured amount does not match order amount')
    if not currency or str(currency).upper() != order.currency.upper():
        raise PaymentConflict('Captured currency does not match order currency')


def process_webhook_event(event_id, event_type, payload):
    """Record and process a signed webhook event.

    Duplicate deliveries of processed/ignored events are no-ops. A failed
    event is retried on a later delivery. Returns the event status.
    """
    from payments.models import Order, WebhookEvent

    provider_order_id, provider_payment_id, amount, currency = (
        _extract_webhook_settlement(payload)
    )
    audit_payload = _sanitize_webhook_payload(
        payload, provider_order_id, provider_payment_id, amount, currency
    )

    with transaction.atomic():
        event, created = WebhookEvent.objects.select_for_update().get_or_create(
            event_id=event_id,
            defaults={
                'event_type': event_type or '',
                'payload': audit_payload,
                'status': WebhookEvent.STATUS_PROCESSING,
            },
        )
        if not created and event.status != WebhookEvent.STATUS_FAILED:
            return event.status

        if event_type not in ('payment.captured', 'order.paid'):
            event.status = WebhookEvent.STATUS_IGNORED
            event.processed_at = timezone.now()
            event.save(update_fields=['status', 'processed_at'])
            return event.status

        order = (
            Order.objects.filter(provider_order_id=provider_order_id).first()
            if provider_order_id
            else None
        )
        if order is None or not provider_payment_id:
            event.status = WebhookEvent.STATUS_IGNORED
            event.processed_at = timezone.now()
            event.save(update_fields=['status', 'processed_at'])
            return event.status

        try:
            _validate_webhook_payment(order, amount, currency)
            settle_order(order, provider_payment_id)
        except PaymentError as exc:
            logger.warning('Webhook settlement failed for event %s: %s', event_id, exc)
            event.status = WebhookEvent.STATUS_FAILED
            event.processed_at = timezone.now()
            event.save(update_fields=['status', 'processed_at'])
            return event.status

        event.status = WebhookEvent.STATUS_PROCESSED
        event.processed_at = timezone.now()
        event.save(update_fields=['status', 'processed_at'])
        return event.status
