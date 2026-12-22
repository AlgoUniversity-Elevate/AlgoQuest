# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import logging

from django.conf import settings
from django.db import transaction
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework import status

from .models import SecurityEvent
from .tasks import send_security_alert_email_task

logger = logging.getLogger(__name__)

VALID_EVENT_TYPES = {t[0] for t in SecurityEvent.EVENT_TYPES}

ADMIN_NOTIFY_EVENT_TYPES = {
    'screen_share_attempt',
    'screen_share_active',
    'printscreen_attempt',
    'devtools_detected',
}


def _notify_admins(event: SecurityEvent) -> None:
    if not settings.SECURITY_ADMIN_EMAILS:
        return
    event_id = event.id

    def _enqueue():
        try:
            send_security_alert_email_task.delay(event_id)
        except Exception:
            logger.exception('Failed to enqueue security alert email for event %s', event_id)

    transaction.on_commit(_enqueue)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def log_event(request):
    event_type = request.data.get('event_type', '').strip()
    if not event_type:
        return Response({'error': 'event_type is required'}, status=status.HTTP_400_BAD_REQUEST)

    if event_type not in VALID_EVENT_TYPES:
        return Response({'error': 'Invalid event_type'}, status=status.HTTP_400_BAD_REQUEST)

    forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '')
    ip = forwarded.split(',')[0].strip() if forwarded else request.META.get('REMOTE_ADDR')

    event = SecurityEvent.objects.create(
        user=request.user,
        event_type=event_type,
        lesson_id=request.data.get('lesson_id'),
        cohort_slug=request.data.get('cohort_slug', ''),
        ip_address=ip or None,
        user_agent=request.META.get('HTTP_USER_AGENT', ''),
        metadata=request.data.get('metadata') or {},
    )

    if event_type in ADMIN_NOTIFY_EVENT_TYPES:
        _notify_admins(event)

    return Response({'logged': True}, status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([IsAdminUser])
def list_events(request):
    qs = SecurityEvent.objects.select_related('user').all()

    if email := request.GET.get('email'):
        qs = qs.filter(user__email__icontains=email)

    if event_type := request.GET.get('event_type'):
        qs = qs.filter(event_type=event_type)

    if cohort := request.GET.get('cohort_slug'):
        qs = qs.filter(cohort_slug=cohort)

    total = qs.count()
    events = [
        {
            'id': e.id,
            'user_email': e.user.email,
            'user_name': e.user.get_full_name() or e.user.email.split('@')[0],
            'event_type': e.event_type,
            'event_label': e.get_event_type_display(),
            'lesson_id': e.lesson_id,
            'cohort_slug': e.cohort_slug,
            'timestamp': e.timestamp.isoformat(),
            'ip_address': e.ip_address,
            'user_agent': e.user_agent,
            'metadata': e.metadata,
        }
        for e in qs[:500]
    ]

    return Response({'total': total, 'events': events})
