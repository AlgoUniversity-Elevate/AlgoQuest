# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Transactional email & calendar invite dispatch for 1:1 mentorship sessions."""

import logging
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.conf import settings
from django.core.mail import EmailMultiAlternatives

from .calendar_utils import build_google_calendar_url, build_session_ics

logger = logging.getLogger(__name__)


def _format_local_time(dt, tz_name: str) -> str:
    try:
        tz = ZoneInfo(tz_name)
    except (ZoneInfoNotFoundError, KeyError):
        tz = ZoneInfo('Asia/Kolkata')
    local_dt = dt.astimezone(tz)
    return local_dt.strftime('%a, %d %b %Y at %I:%M %p %Z')


def _student_name(user) -> str:
    full = f'{user.first_name} {user.last_name}'.strip()
    return full or user.username or user.email


def send_session_invite_emails(session, action: str = 'booked') -> int:
    """
    Send calendar invite emails (with attached .ics) to both the student and the mentor.
    `action` is one of: 'booked', 'rescheduled', 'cancelled'.
    Returns the number of emails successfully dispatched.
    """
    method = 'CANCEL' if action == 'cancelled' else 'REQUEST'
    ics_content = build_session_ics(session, method=method)
    gcal_url = build_google_calendar_url(session)
    mentor_name = session.mentor.display_name
    student_name = _student_name(session.student)
    when_str = _format_local_time(session.start_time, session.mentor.timezone)
    from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'AlgoQuest <noreply@example.com>')

    subject_prefix = {
        'booked': 'Confirmed: 1:1 Mentorship Session',
        'rescheduled': 'Rescheduled: 1:1 Mentorship Session',
        'cancelled': 'Cancelled: 1:1 Mentorship Session',
    }.get(action, '1:1 Mentorship Session Update')
    safe_topic = ' '.join(session.topic.splitlines()).strip()
    subject = f'{subject_prefix} — {safe_topic}'

    recipients = []
    if session.student.email:
        recipients.append(('student', session.student.email, student_name))
    if session.mentor.user.email and session.mentor.user.email != session.student.email:
        recipients.append(('mentor', session.mentor.user.email, mentor_name))

    sent_count = 0
    for role, to_email, recipient_name in recipients:
        other_party = mentor_name if role == 'student' else student_name
        lines = [
            f'Hi {recipient_name},',
            '',
        ]
        if action == 'booked':
            lines.append(f'Your 1:1 mentorship session with {other_party} is confirmed.')
        elif action == 'rescheduled':
            lines.append(f'Your 1:1 mentorship session with {other_party} has been rescheduled.')
        else:
            lines.append(f'Your 1:1 mentorship session with {other_party} has been cancelled.')

        lines.extend([
            '',
            f'Cohort: {session.cohort.name}',
            f'Topic: {session.topic}',
            f'When: {when_str}',
        ])
        if session.meeting_url and action != 'cancelled':
            lines.append(f'Meeting Link: {session.meeting_url}')
        if session.student_agenda:
            lines.append(f'Agenda: {session.student_agenda}')
        if action == 'cancelled' and session.cancellation_reason:
            lines.append(f'Reason: {session.cancellation_reason}')
        if action != 'cancelled':
            lines.extend([
                '',
                f'Add to Google Calendar: {gcal_url}',
                'A calendar invite (.ics) is attached to this email.',
            ])
        else:
            lines.extend([
                '',
                'A calendar cancellation (.ics) is attached to remove this event from your calendar.',
            ])

        body = '\n'.join(lines)
        msg = EmailMultiAlternatives(
            subject=subject,
            body=body,
            from_email=from_email,
            to=[to_email],
        )
        msg.attach(
            'invite.ics',
            ics_content,
            f'text/calendar; method={method}; charset=UTF-8',
        )
        try:
            msg.send(fail_silently=False)
            sent_count += 1
        except Exception:
            logger.exception('Failed to send mentorship %s email to %s', action, to_email)

    return sent_count


def send_session_reminder_emails(session, window_label: str = '24 hours') -> int:
    """Send upcoming session reminder emails to both the student and the mentor."""
    mentor_name = session.mentor.display_name
    student_name = _student_name(session.student)
    when_str = _format_local_time(session.start_time, session.mentor.timezone)
    from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'AlgoQuest <noreply@example.com>')
    safe_topic = ' '.join(session.topic.splitlines()).strip()
    subject = f'Reminder ({window_label}): 1:1 Session — {safe_topic}'

    recipients = []
    if session.student.email:
        recipients.append(('student', session.student.email, student_name))
    if session.mentor.user.email and session.mentor.user.email != session.student.email:
        recipients.append(('mentor', session.mentor.user.email, mentor_name))

    sent_count = 0
    for role, to_email, recipient_name in recipients:
        other_party = mentor_name if role == 'student' else student_name
        lines = [
            f'Hi {recipient_name},',
            '',
            f'This is a reminder that your 1:1 mentorship session with {other_party} starts in about {window_label}.',
            '',
            f'Cohort: {session.cohort.name}',
            f'Topic: {session.topic}',
            f'When: {when_str}',
        ]
        if session.meeting_url:
            lines.append(f'Meeting Link: {session.meeting_url}')
        if session.student_agenda:
            lines.append(f'Agenda: {session.student_agenda}')

        msg = EmailMultiAlternatives(
            subject=subject,
            body='\n'.join(lines),
            from_email=from_email,
            to=[to_email],
        )
        try:
            msg.send(fail_silently=False)
            sent_count += 1
        except Exception:
            logger.exception('Failed to send mentorship reminder email to %s', to_email)

    return sent_count
