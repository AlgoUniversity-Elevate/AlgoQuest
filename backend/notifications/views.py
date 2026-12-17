# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .models import Notification
from .serializers import (
    NotificationPreferenceItemSerializer,
    NotificationSerializer,
)
from .services import (
    disable_channel_for_user,
    get_all_preferences_for_user,
    parse_unsubscribe_token,
    update_preferences_for_user,
)

User = get_user_model()


def _parse_int(raw_value: str | None, default: int, minimum: int, maximum: int) -> int:
    if raw_value is None:
        return default
    try:
        parsed = int(raw_value)
    except ValueError:
        return default
    return max(minimum, min(maximum, parsed))


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_notifications(request):
    limit = _parse_int(request.query_params.get('limit'), default=20, minimum=1, maximum=50)
    offset = _parse_int(request.query_params.get('offset'), default=0, minimum=0, maximum=10000)
    unread_only = request.query_params.get('unread_only', '').lower() == 'true'

    base_qs = Notification.objects.filter(recipient=request.user).select_related('actor')
    counts = base_qs.aggregate(
        total=Count('id'),
        unread=Count('id', filter=Q(is_read=False)),
    )
    unread_count_val = counts['unread']
    total_count = unread_count_val if unread_only else counts['total']

    filtered_qs = base_qs.filter(is_read=False) if unread_only else base_qs
    items = list(filtered_qs[offset:offset + limit])

    return Response({
        'notifications': NotificationSerializer(items, many=True).data,
        'unreadCount': unread_count_val,
        'totalCount': total_count,
        'hasMore': offset + len(items) < total_count,
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def unread_count(request):
    count = Notification.objects.filter(recipient=request.user, is_read=False).count()
    return Response({'unreadCount': count})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_notification_read(request, notification_id):
    try:
        notification = Notification.objects.select_related('actor').get(
            id=notification_id,
            recipient=request.user,
        )
    except Notification.DoesNotExist:
        return Response({'error': 'Notification not found'}, status=status.HTTP_404_NOT_FOUND)

    if not notification.is_read:
        notification.is_read = True
        notification.read_at = timezone.now()
        notification.save(update_fields=['is_read', 'read_at'])

    remaining_unread = Notification.objects.filter(
        recipient=request.user,
        is_read=False,
    ).count()
    return Response({
        'notification': NotificationSerializer(notification).data,
        'unreadCount': remaining_unread,
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_all_notifications_read(request):
    now = timezone.now()
    marked_count = Notification.objects.filter(
        recipient=request.user,
        is_read=False,
    ).update(is_read=True, read_at=now)
    return Response({
        'markedCount': marked_count,
        'unreadCount': 0,
    })


@api_view(['GET', 'PATCH'])
@permission_classes([IsAuthenticated])
def notification_preferences(request):
    if request.method == 'GET':
        return Response({'preferences': get_all_preferences_for_user(request.user)})

    raw_items = request.data.get('preferences')
    if raw_items is None and 'notificationType' in request.data:
        raw_items = [request.data]

    if not isinstance(raw_items, list) or len(raw_items) == 0:
        return Response(
            {'error': 'preferences must be a non-empty list'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    serializer = NotificationPreferenceItemSerializer(data=raw_items, many=True)
    if not serializer.is_valid():
        return Response(
            {'error': 'Invalid notification preference payload', 'details': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    updated = update_preferences_for_user(request.user, serializer.validated_data)
    return Response({'preferences': updated})


@api_view(['POST'])
@permission_classes([AllowAny])
def unsubscribe_notification(request):
    token = request.data.get('token') or request.query_params.get('token', '')
    if not token:
        return Response(
            {'error': 'Unsubscribe token is required.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        parsed = parse_unsubscribe_token(token)
    except ValueError as exc:
        return Response({'error': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    try:
        user = User.objects.get(pk=parsed['user_id'])
    except User.DoesNotExist:
        return Response({'error': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)

    disable_channel_for_user(
        user=user,
        notification_type=parsed['notification_type'],
        channel=parsed['channel'],
    )
    return Response({
        'success': True,
        'notificationType': parsed['notification_type'],
        'channel': parsed['channel'],
        'enabled': False,
    })
