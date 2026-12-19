# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Business logic for Razorpay webhook verification, deduplication, and processing."""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import hashlib
import hmac
import logging
from typing import Optional

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone

from analytics import events, track
from cohorts.models import Cohort
from enrollments.models import Enrollment
from .models import ProcessedRefund, WebhookEvent

logger = logging.getLogger(__name__)
User = get_user_model()


class InvalidWebhookPayloadError(ValueError):
    """Raised when a signed webhook payload contains invalid or missing required fields."""


@dataclass(frozen=True)
class DispatchOutcome:
    """Result of handling a single webhook event inside a savepoint."""

    status: str
    note: str = ''


@dataclass(frozen=True)
class WebhookProcessResult:
    """HTTP-ready result returned to the webhook view."""

    http_status: int
    body: dict


def verify_razorpay_signature(raw_body: bytes, signature: str, secret: str) -> bool:
    """Verify Razorpay X-Razorpay-Signature HMAC-SHA256 digest over raw body bytes."""
    if not secret or not signature:
        return False
    expected = hmac.new(
        secret.encode('utf-8'),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def extract_event_id(headers, payload: dict, raw_body: bytes) -> str:
    """Resolve a deterministic unique event ID for Razorpay webhook deduplication."""
    header_id = str(headers.get('X-Razorpay-Event-Id') or '').strip()
    if header_id:
        return header_id

    payload_id = str(payload.get('id') or payload.get('event_id') or '').strip()
    if payload_id:
        return payload_id

    return f"sha256:{hashlib.sha256(raw_body).hexdigest()}"


def _parse_paise_amount(amount_paise, *, allow_zero: bool = False) -> Optional[Decimal]:
    """Convert Razorpay paise integer/numeric value to rupees; raise on invalid values."""
    if amount_paise is None:
        return None
    if isinstance(amount_paise, bool):
        raise InvalidWebhookPayloadError('Payment amount cannot be a boolean')
    try:
        amount = (Decimal(str(amount_paise)) / Decimal('100')).quantize(Decimal('0.01'))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise InvalidWebhookPayloadError(f'Invalid payment amount: {amount_paise!r}') from exc
    if amount < 0 or (not allow_zero and amount == 0):
        raise InvalidWebhookPayloadError(f'Payment amount must be positive: {amount_paise!r}')
    return amount


def _extract_notes(*entities) -> dict:
    """Merge `notes` dicts across Razorpay entities (ignoring non-dict placeholders like `[]`)."""
    merged: dict = {}
    for entity in entities:
        if isinstance(entity, dict):
            notes = entity.get('notes')
            if isinstance(notes, dict):
                merged.update(notes)
    return merged


def _resolve_user(notes: dict, email: str) -> Optional[User]:
    user_ref = notes.get('userId') or notes.get('user_id')
    if user_ref is not None:
        ref_str = str(user_ref).strip()
        if ref_str.isdigit():
            user = User.objects.filter(pk=int(ref_str)).first()
            if user is not None:
                return user
    if email:
        return User.objects.filter(email__iexact=email).first()
    return None


def _resolve_cohort(notes: dict) -> Optional[Cohort]:
    cohort_ref = (
        notes.get('cohortId')
        or notes.get('cohort_id')
        or notes.get('cohortSlug')
        or notes.get('cohort_slug')
    )
    if cohort_ref is None:
        return None
    ref_str = str(cohort_ref).strip()
    if not ref_str:
        return None
    if ref_str.isdigit():
        cohort = Cohort.objects.filter(pk=int(ref_str)).first()
        if cohort is not None:
            return cohort
    return Cohort.objects.filter(slug=ref_str).first()


def _find_enrollment_and_targets(
    order_id: str,
    payment_id: str,
    notes: dict,
    email: str,
) -> tuple[Optional[Enrollment], Optional[User], Optional[Cohort]]:
    """Locate an Enrollment with row lock, or resolve User and Cohort from metadata."""
    if order_id:
        enrollment = Enrollment.objects.select_for_update().filter(order_id=order_id).first()
        if enrollment is not None:
            return enrollment, enrollment.user, enrollment.cohort

    if payment_id:
        enrollment = Enrollment.objects.select_for_update().filter(payment_id=payment_id).first()
        if enrollment is not None:
            return enrollment, enrollment.user, enrollment.cohort

    user = _resolve_user(notes, email)
    cohort = _resolve_cohort(notes)
    if user is not None and cohort is not None:
        enrollment = Enrollment.objects.select_for_update().filter(
            user=user,
            cohort=cohort,
        ).first()
        return enrollment, user, cohort

    return None, user, cohort


def _handle_payment_success(
    event: WebhookEvent,
    payment_entity: dict,
    order_entity: dict,
) -> DispatchOutcome:
    """Activate enrollment on `payment.captured` or `order.paid` without double-counting."""
    payment_id = str(payment_entity.get('id') or '').strip()
    order_id = str(order_entity.get('id') or payment_entity.get('order_id') or '').strip()
    amount_paise = payment_entity.get('amount')
    if amount_paise is None:
        amount_paise = (
            order_entity.get('amount_paid')
            if order_entity.get('amount_paid') is not None
            else order_entity.get('amount')
        )
    amount = _parse_paise_amount(amount_paise)

    notes = _extract_notes(order_entity, payment_entity)
    email = str(
        notes.get('email')
        or payment_entity.get('email')
        or order_entity.get('email')
        or ''
    ).strip()

    enrollment, user, cohort = _find_enrollment_and_targets(order_id, payment_id, notes, email)

    # Treat refunded as terminal so late or replayed capture events never reactivate it.
    if enrollment is not None and enrollment.status == 'refunded':
        return DispatchOutcome(
            status=WebhookEvent.STATUS_IGNORED,
            note='Enrollment already refunded; ignoring capture event',
        )

    if enrollment is None and (user is None or cohort is None):
        if amount is None:
            raise InvalidWebhookPayloadError('Missing payment amount')
        logger.warning(
            'Razorpay %s webhook %s could not match enrollment, user, or cohort '
            '(order_id=%s, payment_id=%s)',
            event.event_type,
            event.event_id,
            order_id,
            payment_id,
        )
        return DispatchOutcome(
            status=WebhookEvent.STATUS_IGNORED,
            note='No matching enrollment, user, or cohort found',
        )

    if amount is None and (enrollment is None or enrollment.amount <= 0):
        raise InvalidWebhookPayloadError('Missing or non-positive payment amount')

    if enrollment is None:
        enrollment = Enrollment.objects.create(
            user=user,
            cohort=cohort,
            payment_id=payment_id,
            order_id=order_id,
            amount=amount,
            status='active',
        )
        newly_activated = True
    else:
        newly_activated = enrollment.status not in ('active', 'completed')
        changed_fields = []
        if payment_id and (not enrollment.payment_id or newly_activated):
            if enrollment.payment_id != payment_id:
                enrollment.payment_id = payment_id
                changed_fields.append('payment_id')
        if order_id and (not enrollment.order_id or newly_activated):
            if enrollment.order_id != order_id:
                enrollment.order_id = order_id
                changed_fields.append('order_id')
        if amount is not None and (enrollment.amount == 0 or newly_activated):
            if enrollment.amount != amount:
                enrollment.amount = amount
                changed_fields.append('amount')
        if newly_activated:
            enrollment.status = 'active'
            changed_fields.append('status')
        if changed_fields:
            enrollment.save(update_fields=changed_fields)

    if newly_activated:
        Cohort.objects.filter(pk=enrollment.cohort_id).update(
            enrolled_count=F('enrolled_count') + 1
        )
        track(
            events.ENROLLMENT_CREATED,
            user=enrollment.user,
            properties={
                'cohort_id': enrollment.cohort_id,
                'cohort_slug': enrollment.cohort.slug,
                'source': 'razorpay_webhook',
                'event_type': event.event_type,
            },
            groups={'cohort': enrollment.cohort.slug},
        )
        track(
            events.PAYMENT_CAPTURED,
            user=enrollment.user,
            properties={
                'cohort_id': enrollment.cohort_id,
                'order_id': enrollment.order_id,
                'payment_id': enrollment.payment_id,
                'amount': float(enrollment.amount),
                'event_type': event.event_type,
            },
        )

    return DispatchOutcome(status=WebhookEvent.STATUS_PROCESSED)


def _handle_payment_failed(event: WebhookEvent, payment_entity: dict) -> DispatchOutcome:
    """Mark pending or unsettled pre-payment enrollments failed; keep settled enrollments active."""
    payment_id = str(payment_entity.get('id') or '').strip()
    order_id = str(payment_entity.get('order_id') or '').strip()
    notes = _extract_notes(payment_entity)
    email = str(notes.get('email') or payment_entity.get('email') or '').strip()

    enrollment, user, _ = _find_enrollment_and_targets(order_id, payment_id, notes, email)
    if enrollment is not None:
        # POST /api/enrollments creates an active amount=0 row without payment_id before payment;
        # distinguish those unsettled pre-payment rows from already-settled paid enrollments.
        is_unsettled_prepayment = (
            enrollment.status == 'active'
            and enrollment.amount == 0
            and not enrollment.payment_id
        )
        if enrollment.status == 'pending' or is_unsettled_prepayment:
            was_active = enrollment.status == 'active'
            changed_fields = ['status']
            enrollment.status = 'failed'
            if payment_id and not enrollment.payment_id:
                enrollment.payment_id = payment_id
                changed_fields.append('payment_id')
            if order_id and not enrollment.order_id:
                enrollment.order_id = order_id
                changed_fields.append('order_id')
            enrollment.save(update_fields=changed_fields)
            if was_active:
                Cohort.objects.filter(
                    pk=enrollment.cohort_id,
                    enrolled_count__gt=0,
                ).update(enrolled_count=F('enrolled_count') - 1)

    track(
        events.PAYMENT_FAILED,
        user=enrollment.user if enrollment is not None else user,
        properties={
            'order_id': order_id,
            'payment_id': payment_id,
            'error_code': payment_entity.get('error_code') or '',
            'error_description': payment_entity.get('error_description') or '',
        },
    )
    return DispatchOutcome(status=WebhookEvent.STATUS_PROCESSED)


def _handle_refund_processed(
    event: WebhookEvent,
    refund_entity: dict,
    payment_entity: dict,
) -> DispatchOutcome:
    """Deduplicate by refund_id, track cumulative refunds, and revoke once fully refunded."""
    refund_id = str(refund_entity.get('id') or '').strip()
    payment_id = str(refund_entity.get('payment_id') or payment_entity.get('id') or '').strip()
    order_id = str(payment_entity.get('order_id') or refund_entity.get('order_id') or '').strip()
    notes = _extract_notes(payment_entity, refund_entity)
    email = str(notes.get('email') or payment_entity.get('email') or '').strip()

    if not refund_id:
        raise InvalidWebhookPayloadError('Missing refund id')

    refund_amount = _parse_paise_amount(refund_entity.get('amount'))
    payment_refunded_total = _parse_paise_amount(
        payment_entity.get('amount_refunded'),
        allow_zero=True,
    )
    payment_total = _parse_paise_amount(payment_entity.get('amount'))

    if refund_amount is None and payment_refunded_total is None:
        raise InvalidWebhookPayloadError('Missing refund amount')

    # Prefer matching by payment_id for refunds before falling back to order_id/notes.
    enrollment = None
    if payment_id:
        enrollment = Enrollment.objects.select_for_update().filter(payment_id=payment_id).first()
    if enrollment is None:
        enrollment, _, _ = _find_enrollment_and_targets(order_id, payment_id, notes, email)

    if enrollment is None:
        logger.warning(
            'Razorpay refund.processed webhook %s could not match enrollment '
            '(refund_id=%s, payment_id=%s, order_id=%s)',
            event.event_id,
            refund_id,
            payment_id,
            order_id,
        )
        return DispatchOutcome(
            status=WebhookEvent.STATUS_IGNORED,
            note='No matching enrollment found for refund',
        )

    # Deduplicate by Razorpay refund ID so replaying the same refund payload with a new
    # X-Razorpay-Event-Id cannot double-count partial refund totals.
    if ProcessedRefund.objects.filter(refund_id=refund_id).exists():
        return DispatchOutcome(
            status=WebhookEvent.STATUS_PROCESSED,
            note=f'Refund {refund_id} already applied',
        )

    ProcessedRefund.objects.create(
        refund_id=refund_id,
        enrollment=enrollment,
        amount=refund_amount or Decimal('0.00'),
    )

    if enrollment.status == 'refunded':
        return DispatchOutcome(status=WebhookEvent.STATUS_PROCESSED)

    incremented = enrollment.refunded_amount + (refund_amount or Decimal('0.00'))
    new_refunded = max(incremented, payment_refunded_total or Decimal('0.00'))
    total_paid = enrollment.amount if enrollment.amount > 0 else (payment_total or Decimal('0.00'))
    payment_marked_refunded = str(payment_entity.get('status') or '').strip() == 'refunded'

    is_full_refund = (
        (total_paid > 0 and new_refunded >= total_paid)
        or (total_paid == 0 and payment_marked_refunded)
    )

    if not is_full_refund:
        enrollment.refunded_amount = new_refunded
        enrollment.save(update_fields=['refunded_amount'])
        return DispatchOutcome(
            status=WebhookEvent.STATUS_PROCESSED,
            note='Partial refund recorded; enrollment remains active',
        )

    was_enrolled = enrollment.status in ('active', 'completed')
    enrollment.refunded_amount = new_refunded
    enrollment.status = 'refunded'
    enrollment.save(update_fields=['refunded_amount', 'status'])
    if was_enrolled:
        Cohort.objects.filter(
            pk=enrollment.cohort_id,
            enrolled_count__gt=0,
        ).update(enrolled_count=F('enrolled_count') - 1)
    track(
        events.PAYMENT_REFUNDED,
        user=enrollment.user,
        properties={
            'cohort_id': enrollment.cohort_id,
            'refund_id': refund_id,
            'payment_id': payment_id or enrollment.payment_id,
            'order_id': order_id or enrollment.order_id,
            'refunded_amount': float(new_refunded),
        },
    )

    return DispatchOutcome(status=WebhookEvent.STATUS_PROCESSED)


def dispatch_webhook_event(event: WebhookEvent) -> DispatchOutcome:
    """Route a Razorpay webhook event to its handler."""
    raw_payload = event.payload.get('payload')
    payload_data = raw_payload if isinstance(raw_payload, dict) else {}

    def _entity(name: str) -> dict:
        section = payload_data.get(name)
        if isinstance(section, dict):
            entity = section.get('entity')
            if isinstance(entity, dict):
                return entity
        return {}

    payment_entity = _entity('payment')
    order_entity = _entity('order')
    refund_entity = _entity('refund')

    if event.event_type in ('payment.captured', 'order.paid'):
        return _handle_payment_success(event, payment_entity, order_entity)
    if event.event_type == 'payment.failed':
        return _handle_payment_failed(event, payment_entity)
    if event.event_type == 'refund.processed':
        return _handle_refund_processed(event, refund_entity, payment_entity)

    return DispatchOutcome(
        status=WebhookEvent.STATUS_IGNORED,
        note=f'Unhandled event type: {event.event_type}',
    )


def _send_failure_alert(event: WebhookEvent, exc: Exception) -> bool:
    """Alert operators on repeated webhook failures; returns True if email delivered or unnecessary."""
    logger.error(
        'Razorpay webhook %s (%s) failed %s times; alerting admins. Last error: %s',
        event.event_id,
        event.event_type,
        event.attempts,
        exc,
    )
    track(
        events.PAYMENT_WEBHOOK_FAILED,
        properties={
            'event_id': event.event_id,
            'event_type': event.event_type,
            'attempts': event.attempts,
            'error_type': type(exc).__name__,
        },
    )
    recipients = getattr(settings, 'PAYMENT_ADMIN_EMAILS', [])
    if not recipients:
        return True
    try:
        send_mail(
            subject=f"[Payment Alert] Razorpay webhook {event.event_type} failed ({event.attempts}x)",
            message=(
                f"Webhook Event ID: {event.event_id}\n"
                f"Event Type: {event.event_type}\n"
                f"Attempts: {event.attempts}\n"
                f"Received At: {event.received_at}\n"
                f"Last Error: {event.last_error}\n"
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=recipients,
            fail_silently=False,
        )
        return True
    except Exception:
        logger.exception('Failed to send payment webhook failure alert email for %s', event.event_id)
        return False


def _get_or_create_webhook_event(event_id: str, event_type: str, payload: dict) -> WebhookEvent:
    try:
        with transaction.atomic():
            return WebhookEvent.objects.create(
                event_id=event_id,
                event_type=event_type,
                payload=payload,
                status=WebhookEvent.STATUS_PENDING,
            )
    except IntegrityError:
        return WebhookEvent.objects.get(event_id=event_id)


def process_razorpay_webhook(event_id: str, event_type: str, payload: dict) -> WebhookProcessResult:
    """Store, deduplicate, and process a verified Razorpay webhook event safely."""
    event = _get_or_create_webhook_event(event_id, event_type, payload)

    alert_exc: Optional[Exception] = None
    locked_event: Optional[WebhookEvent] = None

    with transaction.atomic():
        locked_event = WebhookEvent.objects.select_for_update().get(pk=event.pk)

        if locked_event.status in (WebhookEvent.STATUS_PROCESSED, WebhookEvent.STATUS_IGNORED):
            return WebhookProcessResult(
                http_status=200,
                body={
                    'received': True,
                    'duplicate': True,
                    'eventId': locked_event.event_id,
                    'status': locked_event.status,
                },
            )

        locked_event.attempts += 1
        try:
            with transaction.atomic():
                outcome = dispatch_webhook_event(locked_event)
        except InvalidWebhookPayloadError as exc:
            locked_event.status = WebhookEvent.STATUS_IGNORED
            locked_event.processed_at = timezone.now()
            locked_event.last_error = str(exc)
            locked_event.save(
                update_fields=['attempts', 'status', 'processed_at', 'last_error', 'updated_at']
            )
            return WebhookProcessResult(
                http_status=400,
                body={
                    'error': str(exc),
                    'eventId': locked_event.event_id,
                },
            )
        except Exception as exc:
            # Savepoint rolled back all domain changes; persist retry state in outer tx.
            logger.exception(
                'Error processing Razorpay webhook %s (%s) on attempt %s',
                locked_event.event_id,
                locked_event.event_type,
                locked_event.attempts,
            )
            locked_event.status = WebhookEvent.STATUS_FAILED
            locked_event.last_error = f"{type(exc).__name__}: {exc}"
            update_fields = ['attempts', 'status', 'last_error', 'updated_at']
            threshold = getattr(settings, 'RAZORPAY_WEBHOOK_FAILURE_ALERT_THRESHOLD', 3)
            # Claim alert delivery atomically under select_for_update() so concurrent retries
            # cannot both trigger duplicate sends.
            if (
                locked_event.attempts >= threshold
                and not locked_event.alert_sent
                and not locked_event.alert_in_progress
            ):
                locked_event.alert_in_progress = True
                update_fields.append('alert_in_progress')
                alert_exc = exc
            locked_event.save(update_fields=update_fields)
        else:
            locked_event.status = outcome.status
            locked_event.processed_at = timezone.now()
            locked_event.last_error = outcome.note
            locked_event.save(
                update_fields=['attempts', 'status', 'processed_at', 'last_error', 'updated_at']
            )
            return WebhookProcessResult(
                http_status=200,
                body={
                    'received': True,
                    'duplicate': False,
                    'eventId': locked_event.event_id,
                    'status': locked_event.status,
                },
            )

    if alert_exc is not None and locked_event is not None:
        delivered = False
        try:
            delivered = _send_failure_alert(locked_event, alert_exc)
        finally:
            if delivered:
                WebhookEvent.objects.filter(pk=locked_event.pk).update(
                    alert_sent=True,
                    alert_in_progress=False,
                )
            else:
                WebhookEvent.objects.filter(pk=locked_event.pk).update(
                    alert_in_progress=False,
                )

    return WebhookProcessResult(
        http_status=500,
        body={
            'error': 'Webhook processing failed',
            'eventId': event.event_id,
        },
    )
