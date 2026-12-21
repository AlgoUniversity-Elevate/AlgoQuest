# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""RFC 5545 iCalendar (.ics) and Google Calendar link builders for 1:1 mentorship sessions."""

from datetime import timezone as dt_timezone
from urllib.parse import urlencode

from django.conf import settings
from django.utils import timezone


def _escape_ics_text(value: str) -> str:
    if not value:
        return ''
    return (
        value.replace('\\', '\\\\')
        .replace('\r\n', '\\n')
        .replace('\n', '\\n')
        .replace('\r', '\\n')
        .replace(';', '\\;')
        .replace(',', '\\,')
    )


def _sanitize_ics_param(value: str) -> str:
    """Sanitize RFC 5545 quoted parameter values (e.g., CN) to avoid breaking quotes/newlines."""
    return (value or '').replace('"', "'").replace('\r', '').replace('\n', ' ').strip()


def _fold_ics_line(line: str) -> str:
    """Fold content lines to <= 75 UTF-8 octets per RFC 5545 Section 3.1."""
    encoded = line.encode('utf-8')
    if len(encoded) <= 75:
        return line
    chunks = []
    start = 0
    limit = 75
    while start < len(encoded):
        end = min(start + limit, len(encoded))
        # If the next byte is a UTF-8 continuation byte (10xxxxxx), back up to the char start
        while end > start and end < len(encoded) and (encoded[end] & 0xC0) == 0x80:
            end -= 1
        chunk = encoded[start:end].decode('utf-8')
        chunks.append(chunk if not chunks else ' ' + chunk)
        start = end
        limit = 74  # subsequent lines include leading space
    return '\r\n'.join(chunks)


def format_ics_utc(dt) -> str:
    """Format an aware datetime as RFC 5545 UTC timestamp (YYYYMMDDTHHMMSSZ)."""
    if timezone.is_naive(dt):
        dt = timezone.make_aware(dt, dt_timezone.utc)
    return dt.astimezone(dt_timezone.utc).strftime('%Y%m%dT%H%M%SZ')


def _organizer_email() -> str:
    raw = getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@algoquest.ai')
    if '<' in raw and '>' in raw:
        return raw.split('<', 1)[1].split('>', 1)[0].strip()
    return raw.strip()


def _student_name(user) -> str:
    full = f'{user.first_name} {user.last_name}'.strip()
    return full or user.username or user.email


def _build_vevent_lines(session, method: str = 'REQUEST') -> list[str]:
    organizer = _organizer_email()
    mentor_name = session.mentor.display_name
    mentor_email = session.mentor.user.email
    student_name = _student_name(session.student)
    student_email = session.student.email

    summary = f'1:1 Mentorship: {session.topic} ({mentor_name} & {student_name})'
    description_parts = [
        f'Cohort: {session.cohort.name}',
        f'Mentor: {mentor_name} ({mentor_email})',
        f'Student: {student_name} ({student_email})',
        f'Topic: {session.topic}',
    ]
    if session.student_agenda:
        description_parts.append(f'Agenda: {session.student_agenda}')
    if session.meeting_url:
        description_parts.append(f'Meeting Link: {session.meeting_url}')
    if method == 'CANCEL' and session.cancellation_reason:
        description_parts.append(f'Cancellation Reason: {session.cancellation_reason}')

    description = '\n'.join(description_parts)
    status = 'CANCELLED' if method == 'CANCEL' else 'CONFIRMED'
    uid = f'mentor-session-{session.calendar_uid}@algoquest.ai'

    lines = [
        'BEGIN:VEVENT',
        f'UID:{uid}',
        f'DTSTAMP:{format_ics_utc(timezone.now())}',
        f'DTSTART:{format_ics_utc(session.start_time)}',
        f'DTEND:{format_ics_utc(session.end_time)}',
        f'SEQUENCE:{session.ics_sequence}',
        f'STATUS:{status}',
        f'SUMMARY:{_escape_ics_text(summary)}',
        f'DESCRIPTION:{_escape_ics_text(description)}',
    ]
    if session.meeting_url:
        lines.append(f'LOCATION:{_escape_ics_text(session.meeting_url)}')
        lines.append(f'URL:{session.meeting_url}')

    lines.append(f'ORGANIZER;CN="AlgoQuest Mentorship":mailto:{organizer}')
    if mentor_email:
        lines.append(
            f'ATTENDEE;CN="{_sanitize_ics_param(mentor_name)}";ROLE=REQ-PARTICIPANT;'
            f'PARTSTAT=ACCEPTED;RSVP=TRUE:mailto:{mentor_email}'
        )
    if student_email:
        lines.append(
            f'ATTENDEE;CN="{_sanitize_ics_param(student_name)}";ROLE=REQ-PARTICIPANT;'
            f'PARTSTAT=ACCEPTED;RSVP=TRUE:mailto:{student_email}'
        )

    if method != 'CANCEL':
        lines.extend([
            'BEGIN:VALARM',
            'TRIGGER:-PT24H',
            'ACTION:DISPLAY',
            f'DESCRIPTION:Reminder: 1:1 session "{_escape_ics_text(session.topic)}" starts in 24 hours.',
            'END:VALARM',
            'BEGIN:VALARM',
            'TRIGGER:-PT15M',
            'ACTION:DISPLAY',
            f'DESCRIPTION:Reminder: 1:1 session "{_escape_ics_text(session.topic)}" starts in 15 minutes.',
            'END:VALARM',
        ])

    lines.append('END:VEVENT')
    return lines


def build_session_ics(session, method: str = 'REQUEST') -> str:
    """Build a complete RFC 5545 VCALENDAR string for a single session invite or cancellation."""
    lines = [
        'BEGIN:VCALENDAR',
        'VERSION:2.0',
        'PRODID:-//AlgoQuest//Mentorship 1:1 Calendar//EN',
        'CALSCALE:GREGORIAN',
        f'METHOD:{method}',
        *_build_vevent_lines(session, method=method),
        'END:VCALENDAR',
    ]
    return '\r\n'.join(_fold_ics_line(line) for line in lines) + '\r\n'


def build_calendar_feed_ics(sessions, calendar_name: str = 'AlgoQuest 1:1 Mentorship') -> str:
    """Build a subscribable RFC 5545 calendar feed containing multiple sessions."""
    lines = [
        'BEGIN:VCALENDAR',
        'VERSION:2.0',
        'PRODID:-//AlgoQuest//Mentorship 1:1 Calendar//EN',
        'CALSCALE:GREGORIAN',
        'METHOD:PUBLISH',
        f'X-WR-CALNAME:{_escape_ics_text(calendar_name)}',
    ]
    for session in sessions:
        method = 'CANCEL' if session.status == 'cancelled' else 'REQUEST'
        lines.extend(_build_vevent_lines(session, method=method))
    lines.append('END:VCALENDAR')
    return '\r\n'.join(_fold_ics_line(line) for line in lines) + '\r\n'


def build_google_calendar_url(session) -> str:
    """Build a direct Google Calendar 'Add Event' template URL for the session."""
    mentor_name = session.mentor.display_name
    student_name = _student_name(session.student)
    details_parts = [
        f'Cohort: {session.cohort.name}',
        f'Mentor: {mentor_name}',
        f'Student: {student_name}',
        f'Topic: {session.topic}',
    ]
    if session.student_agenda:
        details_parts.append(f'Agenda: {session.student_agenda}')
    if session.meeting_url:
        details_parts.append(f'Meeting Link: {session.meeting_url}')

    params = [
        ('action', 'TEMPLATE'),
        ('text', f'1:1 Mentorship: {session.topic} ({mentor_name})'),
        ('dates', f'{format_ics_utc(session.start_time)}/{format_ics_utc(session.end_time)}'),
        ('details', '\n'.join(details_parts)),
    ]
    if session.meeting_url:
        params.append(('location', session.meeting_url))
    if session.mentor.user.email:
        params.append(('add', session.mentor.user.email))
    if session.student.email:
        params.append(('add', session.student.email))

    return f'https://calendar.google.com/calendar/render?{urlencode(params)}'
