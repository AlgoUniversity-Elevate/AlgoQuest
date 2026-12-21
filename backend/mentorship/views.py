# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from datetime import date, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import URLValidator
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from cohorts.models import Cohort
from enrollments.models import Enrollment

from .calendar_utils import build_calendar_feed_ics, build_session_ics
from .emails import send_session_invite_emails
from .models import (
    MentorAvailabilityOverride,
    MentorAvailabilityRule,
    MentorProfile,
    MentorSession,
    StudentCalendarToken,
)
from .serializers import (
    BookSessionInputSerializer,
    CancelSessionInputSerializer,
    MentorAvailabilityOverrideSerializer,
    MentorAvailabilityRuleSerializer,
    MentorProfileSerializer,
    MentorSessionSerializer,
    RescheduleSessionInputSerializer,
    SessionFeedbackInputSerializer,
    SessionNotesInputSerializer,
)
from .slots import compute_open_slots, is_slot_available


def _has_cohort_access(user, cohort: Cohort) -> bool:
    if user.is_staff or user.is_superuser:
        return True
    return Enrollment.objects.filter(
        user=user,
        cohort=cohort,
        status__in=['active', 'completed'],
    ).exists()


def _is_session_participant(user, session: MentorSession) -> bool:
    return (
        user.is_staff
        or user.is_superuser
        or session.student_id == user.id
        or session.mentor.user_id == user.id
    )


def _get_mentor_profile(user):
    return MentorProfile.objects.filter(user=user).first()


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def mentor_list(request):
    """List active mentors, optionally filtered by cohort slug."""
    cohort_slug = request.query_params.get('cohort', '').strip()
    qs = MentorProfile.objects.filter(is_active=True).select_related('user', 'instructor').prefetch_related(
        'cohorts', 'availability_rules'
    )
    if cohort_slug:
        qs = qs.filter(cohorts__slug=cohort_slug)

    my_mentor_profile = _get_mentor_profile(request.user)
    token_obj, _ = StudentCalendarToken.objects.get_or_create(user=request.user)

    return Response({
        'mentors': MentorProfileSerializer(qs.distinct(), many=True).data,
        'is_mentor': my_mentor_profile is not None and my_mentor_profile.is_active,
        'student_calendar_feed_url': f'/api/mentorship/calendar/{token_obj.token}.ics',
        'mentor_calendar_feed_url': (
            f'/api/mentorship/calendar/{my_mentor_profile.calendar_feed_token}.ics'
            if my_mentor_profile
            else None
        ),
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def mentor_slots(request, mentor_id):
    """Return open bookable UTC time slots for a mentor over a date range."""
    mentor = get_object_or_404(MentorProfile.objects.select_related('user'), pk=mentor_id, is_active=True)

    today = timezone.localdate()
    from_raw = request.query_params.get('from')
    to_raw = request.query_params.get('to')
    try:
        from_date = date.fromisoformat(from_raw) if from_raw else today
        to_date = date.fromisoformat(to_raw) if to_raw else from_date + timedelta(days=13)
    except ValueError:
        return Response(
            {'error': 'Invalid date format. Use YYYY-MM-DD.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if to_date < from_date:
        return Response(
            {'error': '"to" date must be on or after "from" date.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    slots = compute_open_slots(mentor, from_date, to_date)
    return Response({
        'mentor_id': mentor.id,
        'timezone': mentor.timezone,
        'from': from_date.isoformat(),
        'to': to_date.isoformat(),
        'slots': [
            {
                'start_time': s['start_time'].isoformat(),
                'end_time': s['end_time'].isoformat(),
                'duration_minutes': s['duration_minutes'],
            }
            for s in slots
        ],
    })


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def session_list_create(request):
    """
    GET: List current user's mentorship sessions (as student, mentor, or both).
    POST: Book an open 1:1 mentor slot and send calendar invites to both parties.
    """
    if request.method == 'GET':
        role = request.query_params.get('role', 'all')
        status_filter = request.query_params.get('status', '').strip()
        cohort_slug = request.query_params.get('cohort', '').strip()

        base_qs = MentorSession.objects.select_related(
            'mentor__user', 'mentor__instructor', 'student', 'cohort'
        )
        if role == 'student':
            qs = base_qs.filter(student=request.user)
        elif role == 'mentor':
            qs = base_qs.filter(mentor__user=request.user)
        else:
            qs = base_qs.filter(student=request.user) | base_qs.filter(mentor__user=request.user)
            qs = qs.distinct()

        if status_filter:
            qs = qs.filter(status=status_filter)
        if cohort_slug:
            qs = qs.filter(cohort__slug=cohort_slug)

        return Response({
            'sessions': MentorSessionSerializer(qs.order_by('start_time'), many=True).data,
        })

    # POST: book a new 1:1 session
    serializer = BookSessionInputSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    data = serializer.validated_data
    cohort = get_object_or_404(Cohort, slug=data['cohort_slug'], is_active=True)
    if not _has_cohort_access(request.user, cohort):
        return Response(
            {'error': 'Active cohort enrollment is required to book 1:1 mentorship sessions.', 'code': 'enrollment_required'},
            status=status.HTTP_403_FORBIDDEN,
        )

    mentor = get_object_or_404(
        MentorProfile.objects.select_related('user', 'instructor'),
        pk=data['mentor_id'],
        is_active=True,
    )
    if not mentor.cohorts.filter(pk=cohort.pk).exists():
        return Response(
            {'error': 'This mentor is not assigned to the selected cohort.'},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if mentor.user_id == request.user.id:
        return Response(
            {'error': 'You cannot book a 1:1 session with yourself.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    start_time = data['start_time']
    end_time = data['end_time']

    with transaction.atomic():
        # Lock the mentor row to prevent concurrent double-booking
        mentor_locked = MentorProfile.objects.select_for_update().get(pk=mentor.pk)

        if not is_slot_available(mentor_locked, start_time, end_time):
            return Response(
                {'error': 'Selected time slot is no longer available.', 'code': 'slot_unavailable'},
                status=status.HTTP_409_CONFLICT,
            )

        # Ensure the student does not already have an overlapping scheduled session
        student_conflict = MentorSession.objects.filter(
            student=request.user,
            status='scheduled',
            start_time__lt=end_time,
            end_time__gt=start_time,
        ).exists()
        if student_conflict:
            return Response(
                {'error': 'You already have another 1:1 session booked during this time.', 'code': 'student_conflict'},
                status=status.HTTP_409_CONFLICT,
            )

        session = MentorSession.objects.create(
            mentor=mentor_locked,
            student=request.user,
            cohort=cohort,
            start_time=start_time,
            end_time=end_time,
            topic=data['topic'],
            student_agenda=data.get('student_agenda', ''),
            meeting_url=mentor_locked.meeting_url,
            status='scheduled',
        )

    invites_sent = send_session_invite_emails(session, action='booked')
    return Response(
        {
            'session': MentorSessionSerializer(session).data,
            'invites_sent': invites_sent,
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def session_detail(request, session_id):
    """Retrieve a single mentorship session (participants or staff only)."""
    session = get_object_or_404(
        MentorSession.objects.select_related('mentor__user', 'mentor__instructor', 'student', 'cohort'),
        pk=session_id,
    )
    if not _is_session_participant(request.user, session):
        return Response({'error': 'Not authorized to view this session.'}, status=status.HTTP_403_FORBIDDEN)

    return Response({'session': MentorSessionSerializer(session).data})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def reschedule_session(request, session_id):
    """Reschedule an existing scheduled session to a new open slot and send updated invites."""
    session = get_object_or_404(
        MentorSession.objects.select_related('mentor__user', 'mentor__instructor', 'student', 'cohort'),
        pk=session_id,
    )
    if not _is_session_participant(request.user, session):
        return Response({'error': 'Not authorized to reschedule this session.'}, status=status.HTTP_403_FORBIDDEN)
    if session.status != 'scheduled':
        return Response(
            {'error': 'Only scheduled sessions can be rescheduled.'},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if session.start_time <= timezone.now():
        return Response(
            {'error': 'Cannot reschedule a session that has already started.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    serializer = RescheduleSessionInputSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    new_start = serializer.validated_data['start_time']
    new_end = serializer.validated_data['end_time']
    if new_start == session.start_time and new_end == session.end_time:
        return Response(
            {'error': 'New time slot must be different from the current session time.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    with transaction.atomic():
        mentor_locked = MentorProfile.objects.select_for_update().get(pk=session.mentor_id)
        if not is_slot_available(mentor_locked, new_start, new_end, exclude_session_id=session.pk):
            return Response(
                {'error': 'Selected time slot is not available.', 'code': 'slot_unavailable'},
                status=status.HTTP_409_CONFLICT,
            )

        student_conflict = MentorSession.objects.filter(
            student=session.student,
            status='scheduled',
            start_time__lt=new_end,
            end_time__gt=new_start,
        ).exclude(pk=session.pk).exists()
        if student_conflict:
            return Response(
                {'error': 'Student already has another session during this time.', 'code': 'student_conflict'},
                status=status.HTTP_409_CONFLICT,
            )

        session.start_time = new_start
        session.end_time = new_end
        session.ics_sequence += 1
        session.reminder_24h_sent_at = None
        session.reminder_1h_sent_at = None
        session.save(update_fields=[
            'start_time',
            'end_time',
            'ics_sequence',
            'reminder_24h_sent_at',
            'reminder_1h_sent_at',
            'updated_at',
        ])

    invites_sent = send_session_invite_emails(session, action='rescheduled')
    return Response({
        'session': MentorSessionSerializer(session).data,
        'invites_sent': invites_sent,
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def cancel_session(request, session_id):
    """Cancel a scheduled session and send METHOD:CANCEL calendar invites to both parties."""
    session = get_object_or_404(
        MentorSession.objects.select_related('mentor__user', 'mentor__instructor', 'student', 'cohort'),
        pk=session_id,
    )
    if not _is_session_participant(request.user, session):
        return Response({'error': 'Not authorized to cancel this session.'}, status=status.HTTP_403_FORBIDDEN)
    if session.status != 'scheduled':
        return Response(
            {'error': 'Only scheduled sessions can be cancelled.'},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if session.start_time <= timezone.now():
        return Response(
            {'error': 'Cannot cancel a session that has already started.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    serializer = CancelSessionInputSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    session.status = 'cancelled'
    session.cancelled_by = request.user
    session.cancellation_reason = serializer.validated_data.get('reason', '')
    session.ics_sequence += 1
    session.save(update_fields=[
        'status',
        'cancelled_by',
        'cancellation_reason',
        'ics_sequence',
        'updated_at',
    ])

    invites_sent = send_session_invite_emails(session, action='cancelled')
    return Response({
        'session': MentorSessionSerializer(session).data,
        'invites_sent': invites_sent,
    })


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def update_session_notes(request, session_id):
    """Update student notes, mentor notes, action items, or mark session completed."""
    session = get_object_or_404(
        MentorSession.objects.select_related('mentor__user', 'mentor__instructor', 'student', 'cohort'),
        pk=session_id,
    )
    if not _is_session_participant(request.user, session):
        return Response({'error': 'Not authorized to edit notes for this session.'}, status=status.HTTP_403_FORBIDDEN)

    serializer = SessionNotesInputSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    data = serializer.validated_data
    is_mentor_or_staff = request.user.is_staff or request.user.is_superuser or session.mentor.user_id == request.user.id
    is_student = session.student_id == request.user.id

    update_fields = ['updated_at']
    if 'student_notes' in data:
        if not (is_student or request.user.is_staff):
            return Response({'error': 'Only the student can edit student notes.'}, status=status.HTTP_403_FORBIDDEN)
        session.student_notes = data['student_notes']
        update_fields.append('student_notes')

    if 'mentor_notes' in data:
        if not is_mentor_or_staff:
            return Response({'error': 'Only the mentor can edit mentor notes.'}, status=status.HTTP_403_FORBIDDEN)
        session.mentor_notes = data['mentor_notes']
        update_fields.append('mentor_notes')

    if 'action_items' in data:
        session.action_items = [item.strip() for item in data['action_items'] if item.strip()]
        update_fields.append('action_items')

    if 'status' in data:
        if not is_mentor_or_staff:
            return Response({'error': 'Only the mentor or staff can update session status.'}, status=status.HTTP_403_FORBIDDEN)
        if session.status == 'cancelled':
            return Response({'error': 'Cannot change status of a cancelled session.'}, status=status.HTTP_400_BAD_REQUEST)
        session.status = data['status']
        update_fields.append('status')

    session.save(update_fields=update_fields)
    return Response({'session': MentorSessionSerializer(session).data})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def submit_session_feedback(request, session_id):
    """Allow the student to submit rating (1-5) and feedback for a session."""
    session = get_object_or_404(
        MentorSession.objects.select_related('mentor__user', 'mentor__instructor', 'student', 'cohort'),
        pk=session_id,
    )
    if session.student_id != request.user.id:
        return Response({'error': 'Only the booked student can submit session feedback.'}, status=status.HTTP_403_FORBIDDEN)
    if session.status == 'cancelled':
        return Response({'error': 'Cannot submit feedback for a cancelled session.'}, status=status.HTTP_400_BAD_REQUEST)

    serializer = SessionFeedbackInputSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    session.student_rating = serializer.validated_data['rating']
    session.student_feedback = serializer.validated_data.get('feedback', '')
    session.feedback_submitted_at = timezone.now()
    session.save(update_fields=['student_rating', 'student_feedback', 'feedback_submitted_at', 'updated_at'])

    return Response({'session': MentorSessionSerializer(session).data})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def download_session_ics(request, session_id):
    """Download an RFC 5545 .ics calendar file for a specific session."""
    session = get_object_or_404(
        MentorSession.objects.select_related('mentor__user', 'mentor__instructor', 'student', 'cohort'),
        pk=session_id,
    )
    if not _is_session_participant(request.user, session):
        return Response({'error': 'Not authorized to download this calendar invite.'}, status=status.HTTP_403_FORBIDDEN)

    method = 'CANCEL' if session.status == 'cancelled' else 'REQUEST'
    ics_body = build_session_ics(session, method=method)
    response = HttpResponse(ics_body, content_type='text/calendar; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="mentorship-session-{session.id}.ics"'
    return response


@api_view(['GET'])
@permission_classes([AllowAny])
def calendar_feed_ics(request, token):
    """Subscribable iCalendar (.ics) feed authenticated by a secret mentor or student UUID token."""
    mentor = MentorProfile.objects.select_related('user').filter(calendar_feed_token=token).first()
    if mentor:
        sessions = MentorSession.objects.filter(
            mentor=mentor,
            status__in=['scheduled', 'completed'],
        ).select_related('mentor__user', 'mentor__instructor', 'student', 'cohort')
        cal_name = f'AlgoQuest Mentorship — {mentor.display_name}'
    else:
        student_token = StudentCalendarToken.objects.select_related('user').filter(token=token).first()
        if not student_token:
            return Response({'error': 'Calendar feed not found.'}, status=status.HTTP_404_NOT_FOUND)
        sessions = MentorSession.objects.filter(
            student=student_token.user,
            status__in=['scheduled', 'completed'],
        ).select_related('mentor__user', 'mentor__instructor', 'student', 'cohort')
        cal_name = 'AlgoQuest 1:1 Mentorship Sessions'

    ics_body = build_calendar_feed_ics(sessions, calendar_name=cal_name)
    response = HttpResponse(ics_body, content_type='text/calendar; charset=utf-8')
    response['Content-Disposition'] = 'inline; filename="algoquest-mentorship.ics"'
    return response


@api_view(['GET', 'PUT'])
@permission_classes([IsAuthenticated])
def mentor_availability(request):
    """View or replace the logged-in mentor's weekly availability rules and profile settings."""
    mentor = _get_mentor_profile(request.user)
    if not mentor:
        return Response({'error': 'You do not have a mentor profile.'}, status=status.HTTP_403_FORBIDDEN)

    if request.method == 'GET':
        return Response({
            'mentor': MentorProfileSerializer(mentor).data,
            'rules': MentorAvailabilityRuleSerializer(mentor.availability_rules.all(), many=True).data,
            'overrides': MentorAvailabilityOverrideSerializer(
                mentor.availability_overrides.filter(date__gte=timezone.localdate()),
                many=True,
            ).data,
        })

    # PUT: update mentor profile settings (optional) + replace weekly rules
    if 'timezone' in request.data:
        tz_name = request.data['timezone']
        try:
            ZoneInfo(tz_name)
        except (ZoneInfoNotFoundError, KeyError):
            return Response({'timezone': f'Invalid IANA timezone: {tz_name}'}, status=status.HTTP_400_BAD_REQUEST)
        mentor.timezone = tz_name

    if 'meeting_url' in request.data:
        raw_url = (request.data['meeting_url'] or '').strip()
        if raw_url:
            validator = URLValidator(schemes=['http', 'https'])
            try:
                validator(raw_url)
            except DjangoValidationError:
                return Response(
                    {'meeting_url': 'Enter a valid http:// or https:// URL.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        mentor.meeting_url = raw_url

    if 'buffer_minutes' in request.data:
        try:
            buf = int(request.data['buffer_minutes'])
            if buf < 0 or buf > 120:
                raise ValueError
            mentor.buffer_minutes = buf
        except (TypeError, ValueError):
            return Response({'buffer_minutes': 'Must be an integer between 0 and 120.'}, status=status.HTTP_400_BAD_REQUEST)

    if 'default_session_duration_minutes' in request.data:
        try:
            dur = int(request.data['default_session_duration_minutes'])
            if dur < 15 or dur > 180:
                raise ValueError
            mentor.default_session_duration_minutes = dur
        except (TypeError, ValueError):
            return Response(
                {'default_session_duration_minutes': 'Must be an integer between 15 and 180.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

    rules_data = request.data.get('rules')
    if rules_data is not None:
        rule_serializer = MentorAvailabilityRuleSerializer(data=rules_data, many=True)
        if not rule_serializer.is_valid():
            return Response({'rules': rule_serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
    else:
        rule_serializer = None

    with transaction.atomic():
        mentor.save()
        if rule_serializer is not None:
            mentor.availability_rules.all().delete()
            for item in rule_serializer.validated_data:
                MentorAvailabilityRule.objects.create(mentor=mentor, **item)

    return Response({
        'mentor': MentorProfileSerializer(mentor).data,
        'rules': MentorAvailabilityRuleSerializer(mentor.availability_rules.all(), many=True).data,
    })


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def mentor_overrides(request):
    """List or create date-specific availability overrides for the logged-in mentor."""
    mentor = _get_mentor_profile(request.user)
    if not mentor:
        return Response({'error': 'You do not have a mentor profile.'}, status=status.HTTP_403_FORBIDDEN)

    if request.method == 'GET':
        overrides = mentor.availability_overrides.filter(date__gte=timezone.localdate())
        return Response({'overrides': MentorAvailabilityOverrideSerializer(overrides, many=True).data})

    serializer = MentorAvailabilityOverrideSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    override = MentorAvailabilityOverride.objects.create(mentor=mentor, **serializer.validated_data)
    return Response(
        {'override': MentorAvailabilityOverrideSerializer(override).data},
        status=status.HTTP_201_CREATED,
    )


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def mentor_override_delete(request, override_id):
    """Delete a date-specific availability override belonging to the logged-in mentor."""
    mentor = _get_mentor_profile(request.user)
    if not mentor:
        return Response({'error': 'You do not have a mentor profile.'}, status=status.HTTP_403_FORBIDDEN)

    override = get_object_or_404(MentorAvailabilityOverride, pk=override_id, mentor=mentor)
    override.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)
