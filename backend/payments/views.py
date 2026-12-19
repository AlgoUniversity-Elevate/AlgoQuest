# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import json
import logging

from django.conf import settings
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .services import (
    extract_event_id,
    process_razorpay_webhook,
    verify_razorpay_signature,
)

logger = logging.getLogger(__name__)


@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def razorpay_webhook(request):
    """Receive and verify Razorpay webhook events as the authoritative payment signal."""
    # Read raw bytes before DRF parses request.data so HMAC matches wire bytes exactly.
    raw_body = request._request.body

    secret = getattr(settings, 'RAZORPAY_WEBHOOK_SECRET', '')
    if not secret:
        logger.error('RAZORPAY_WEBHOOK_SECRET is not configured')
        return Response(
            {'error': 'Webhook secret is not configured'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    signature = (request.headers.get('X-Razorpay-Signature') or '').strip()
    if not verify_razorpay_signature(raw_body, signature, secret):
        return Response(
            {'error': 'Invalid webhook signature'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        payload = json.loads(raw_body.decode('utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return Response(
            {'error': 'Invalid JSON payload'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not isinstance(payload, dict):
        return Response(
            {'error': 'Webhook payload must be a JSON object'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    event_type = str(payload.get('event') or '').strip()
    if not event_type:
        return Response(
            {'error': 'Missing event type'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    event_id = extract_event_id(request.headers, payload, raw_body)
    result = process_razorpay_webhook(event_id, event_type, payload)
    return Response(result.body, status=result.http_status)
