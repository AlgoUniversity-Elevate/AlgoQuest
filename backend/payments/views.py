# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
import logging
from decimal import Decimal

from django.conf import settings
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from cohorts.models import Cohort, PricingPlan
from enrollments.models import Enrollment
from enrollments.serializers import EnrollmentSerializer

from .models import Order, WebhookEvent
from .serializers import CreateOrderSerializer, VerifyPaymentSerializer
from .services import (
    PaymentConflict,
    PaymentError,
    PaymentNotConfigured,
    create_provider_order,
    payments_enabled,
    process_webhook_event,
    settle_order,
    verify_payment_signature,
    verify_webhook_signature,
)

logger = logging.getLogger(__name__)

GENERIC_PROVIDER_ERROR = 'Payment provider unavailable'
GENERIC_SETTLEMENT_ERROR = 'Payment could not be applied'


@api_view(['POST'])
def create_order(request):
    """Create a local Order with the server-side price and a provider order."""
    if not payments_enabled():
        return Response(
            {'error': 'Payments are not configured'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    serializer = CreateOrderSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(
            {'error': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    data = serializer.validated_data
    lookup = data.get('cohortId') or data.get('cohortSlug')
    active = Cohort.objects.filter(is_active=True)
    try:
        if str(lookup).isdigit():
            cohort = active.get(id=lookup)
        else:
            cohort = active.get(slug=lookup)
    except Cohort.DoesNotExist:
        return Response({'error': 'Cohort not found'}, status=status.HTTP_404_NOT_FOUND)

    try:
        plan = PricingPlan.objects.get(cohort=cohort, plan_id=data['planId'])
    except PricingPlan.DoesNotExist:
        return Response(
            {'error': 'Pricing plan not found'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    already_enrolled = Enrollment.objects.filter(
        user=request.user,
        cohort=cohort,
        status__in=['active', 'completed'],
    ).exists()
    if already_enrolled:
        return Response(
            {'error': 'Already enrolled in this cohort'},
            status=status.HTTP_409_CONFLICT,
        )

    amount = plan.total
    amount_paise = int((amount * Decimal(100)).to_integral_value())
    if amount_paise <= 0:
        return Response(
            {'error': 'Pricing plan is not payable'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    currency = 'INR'
    order = Order.objects.create(
        user=request.user,
        cohort=cohort,
        plan_id=plan.plan_id,
        amount=amount,
        currency=currency,
        status=Order.STATUS_PENDING,
    )
    try:
        provider_order_id = create_provider_order(amount_paise, currency, str(order.id))
    except PaymentNotConfigured:
        order.status = Order.STATUS_FAILED
        order.save(update_fields=['status'])
        return Response(
            {'error': 'Payments are not configured'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    except PaymentError as exc:
        logger.error(
            'Failed to create provider order for local order %s: %s', order.id, exc
        )
        order.status = Order.STATUS_FAILED
        order.save(update_fields=['status'])
        return Response(
            {'error': GENERIC_PROVIDER_ERROR},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    order.provider_order_id = provider_order_id
    order.save(update_fields=['provider_order_id'])

    return Response(
        {
            'orderId': str(order.id),
            'providerOrderId': provider_order_id,
            'amountPaise': amount_paise,
            'currency': currency,
            'keyId': settings.RAZORPAY_KEY_ID,
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(['POST'])
def verify_payment(request):
    """Verify the checkout signature and atomically settle the order."""
    if not payments_enabled():
        return Response(
            {'error': 'Payments are not configured'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    serializer = VerifyPaymentSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(
            {'error': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    data = serializer.validated_data
    try:
        order = Order.objects.select_related('cohort').get(
            provider_order_id=data['razorpay_order_id']
        )
    except Order.DoesNotExist:
        return Response({'error': 'Order not found'}, status=status.HTTP_404_NOT_FOUND)

    if order.user_id != request.user.id:
        return Response({'error': 'Order not found'}, status=status.HTTP_404_NOT_FOUND)

    try:
        signature_valid = verify_payment_signature(
            data['razorpay_order_id'],
            data['razorpay_payment_id'],
            data['razorpay_signature'],
        )
    except PaymentNotConfigured:
        return Response(
            {'error': 'Payments are not configured'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    if not signature_valid:
        return Response(
            {'error': 'Invalid payment signature'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        result = settle_order(order, data['razorpay_payment_id'])
    except PaymentConflict as exc:
        logger.warning('Payment settlement conflict for order %s: %s', order.id, exc)
        return Response(
            {'error': GENERIC_SETTLEMENT_ERROR},
            status=status.HTTP_409_CONFLICT,
        )

    return Response(
        {
            'success': True,
            'enrollment': EnrollmentSerializer(result['enrollment']).data,
            'redirectUrl': result['redirectUrl'],
        },
        status=status.HTTP_200_OK,
    )


@api_view(['POST'])
@permission_classes([AllowAny])
def razorpay_webhook(request):
    """Receive signed provider webhooks so payment grants access without a browser."""
    if not payments_enabled():
        return Response(
            {'error': 'Payments are not configured'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    raw_body = request.body
    signature = request.headers.get('X-Razorpay-Signature', '')
    try:
        signature_valid = verify_webhook_signature(raw_body, signature)
    except PaymentNotConfigured:
        return Response(
            {'error': 'Payments are not configured'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    if not signature_valid:
        return Response(
            {'error': 'Invalid webhook signature'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        payload = json.loads(raw_body.decode('utf-8'))
    except (UnicodeDecodeError, ValueError):
        return Response({'error': 'Invalid payload'}, status=status.HTTP_400_BAD_REQUEST)
    if not isinstance(payload, dict):
        return Response({'error': 'Invalid payload'}, status=status.HTTP_400_BAD_REQUEST)

    event_type = payload.get('event', '')
    event_id = (
        payload.get('id')
        or request.headers.get('X-Razorpay-Event-Id')
        or hashlib.sha256(raw_body).hexdigest()
    )
    event_status = process_webhook_event(str(event_id), event_type, payload)
    response_status = (
        status.HTTP_500_INTERNAL_SERVER_ERROR
        if event_status == WebhookEvent.STATUS_FAILED
        else status.HTTP_200_OK
    )
    return Response({'status': event_status}, status=response_status)
