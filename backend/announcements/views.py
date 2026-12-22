from announcements.services.delivery import send_announcement
from django.shortcuts import get_object_or_404
from rest_framework import status
from django.http import HttpResponse, HttpResponseRedirect
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response

from .models import Announcement, AnnouncementRecipient
from .serializers import AnnouncementSerializer


@api_view(['GET', 'POST'])
@permission_classes([IsAdminUser])
def announcements_list_create(request):
    if request.method == 'GET':
        announcements = Announcement.objects.select_related('batch')
        serializer = AnnouncementSerializer(announcements, many=True)
        return Response(serializer.data)

    serializer = AnnouncementSerializer(data=request.data)

    if serializer.is_valid():
        announcement = serializer.save(created_by=request.user)
        return Response(
            AnnouncementSerializer(announcement).data,
            status=status.HTTP_201_CREATED,
        )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET', 'PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAdminUser])
def announcement_detail(request, announcement_id):
    announcement = get_object_or_404(
        Announcement,
        id=announcement_id,
    )

    if request.method == 'GET':
        serializer = AnnouncementSerializer(announcement)
        return Response(serializer.data)

    if request.method in ['PUT', 'PATCH']:
        serializer = AnnouncementSerializer(
            announcement,
            data=request.data,
            partial=request.method == 'PATCH',
        )

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST,
        )

    if announcement.status != Announcement.STATUS_DRAFT:
        return Response(
            {'error': 'Only draft announcements can be deleted.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    announcement.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(['GET'])
@permission_classes([IsAdminUser])
def announcement_preview(request, announcement_id):
    announcement = get_object_or_404(
        Announcement,
        id=announcement_id,
    )

    serializer = AnnouncementSerializer(announcement)
    return Response({
        'preview': serializer.data,
        'message': 'This is a preview. No emails have been sent.',
    })
def track_announcement_open(request, token):
    recipient = get_object_or_404(
        AnnouncementRecipient,
        tracking_token=token,
    )

    if recipient.opened_at is None:
        recipient.opened_at = timezone.now()
        recipient.save(update_fields=['opened_at'])

    # Return a transparent 1x1 image.
    pixel = (
        b'GIF89a\x01\x00\x01\x00\x80\x00\x00'
        b'\x00\x00\x00\xff\xff\xff!'
        b'\xf9\x04\x01\x00\x00\x00\x00,'
        b'\x00\x00\x00\x00\x01\x00\x01\x00'
        b'\x00\x02\x02D\x01\x00;'
    )

    return HttpResponse(
        pixel,
        content_type='image/gif',
    )
def track_announcement_click(request, token):
    recipient = get_object_or_404(
        AnnouncementRecipient,
        tracking_token=token,
    )

    if not recipient.announcement.target_url:
        return HttpResponse(
            'No destination link is configured.',
            status=404,
        )

    recipient.click_count += 1

    if recipient.clicked_at is None:
        recipient.clicked_at = timezone.now()

    recipient.save(
        update_fields=['click_count', 'clicked_at']
    )

    return HttpResponseRedirect(
        recipient.announcement.target_url
    )


@api_view(['GET'])
@permission_classes([IsAdminUser])
def announcement_stats(request, announcement_id):
    announcement = get_object_or_404(
        Announcement,
        id=announcement_id,
    )

    recipients = announcement.recipients.all()

    return Response({
        'announcement_id': announcement.id,
        'title': announcement.title,
        'total_recipients': recipients.count(),
        'sent': recipients.filter(
            delivery_status='sent'
        ).count(),
        'failed': recipients.filter(
            delivery_status='failed'
        ).count(),
        'opened': recipients.filter(
            opened_at__isnull=False
        ).count(),
        'unique_clickers': recipients.filter(
            clicked_at__isnull=False
        ).count(),
        'total_clicks': sum(
            recipients.values_list('click_count', flat=True)
        ),
    })
@api_view(['POST'])
@permission_classes([IsAdminUser])
def schedule_announcement(request, announcement_id):
    announcement = get_object_or_404(
        Announcement,
        id=announcement_id,
    )

    if announcement.status != Announcement.STATUS_DRAFT:
        return Response(
            {'error': 'Only draft announcements can be scheduled.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    scheduled_at = request.data.get('scheduled_at')

    if not scheduled_at:
        return Response(
            {'error': 'scheduled_at is required.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    from django.utils.dateparse import parse_datetime

    scheduled_time = parse_datetime(scheduled_at)

    if scheduled_time is None:
        return Response(
            {'error': 'Invalid date and time format.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if timezone.is_naive(scheduled_time):
        return Response(
            {'error': 'Please include a timezone in the date and time.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if scheduled_time <= timezone.now():
        return Response(
            {'error': 'Scheduled time must be in the future.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    announcement.scheduled_at = scheduled_time
    announcement.status = Announcement.STATUS_SCHEDULED
    announcement.save(
        update_fields=['scheduled_at', 'status', 'updated_at']
    )

    return Response({
        'message': 'Announcement scheduled successfully.',
        'announcement': AnnouncementSerializer(announcement).data,
    })
@api_view(['POST'])
@permission_classes([IsAdminUser])
def send_announcement_now(request, announcement_id):
    announcement = get_object_or_404(
        Announcement,
        id=announcement_id,
    )

    if announcement.status != Announcement.STATUS_DRAFT:
        return Response(
            {'error': 'Only draft announcements can be sent.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    result = send_announcement(announcement)

    return Response({
        'message': result['message'],
        'sent': result['sent'],
        'failed': result['failed'],
    })
