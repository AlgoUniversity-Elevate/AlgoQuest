# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Timezone-aware open slot calculation and booking validation for mentors."""

from datetime import date, datetime, timedelta, timezone as dt_timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.utils import timezone

from .models import MentorAvailabilityOverride, MentorAvailabilityRule, MentorProfile, MentorSession

MAX_SLOT_QUERY_DAYS = 31


def _mentor_tz(mentor: MentorProfile) -> ZoneInfo:
    try:
        return ZoneInfo(mentor.timezone)
    except (ZoneInfoNotFoundError, KeyError):
        return ZoneInfo('Asia/Kolkata')


def _overlaps(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool:
    return a_start < b_end and b_start < a_end


def compute_open_slots(
    mentor: MentorProfile,
    from_date: date,
    to_date: date,
    *,
    now: datetime | None = None,
    exclude_session_id: int | None = None,
) -> list[dict]:
    """
    Compute available bookable UTC slots for `mentor` between `from_date` and `to_date` (inclusive).
    Returns a list of dicts: {'start_time': datetime(UTC), 'end_time': datetime(UTC), 'duration_minutes': int}.
    """
    if to_date < from_date:
        return []
    if (to_date - from_date).days > MAX_SLOT_QUERY_DAYS:
        to_date = from_date + timedelta(days=MAX_SLOT_QUERY_DAYS)

    tz = _mentor_tz(mentor)
    now_utc = (now or timezone.now()).astimezone(dt_timezone.utc)
    buffer_delta = timedelta(minutes=mentor.buffer_minutes)

    rules_by_day: dict[int, list[MentorAvailabilityRule]] = {}
    for rule in mentor.availability_rules.filter(is_active=True):
        rules_by_day.setdefault(rule.day_of_week, []).append(rule)

    overrides_by_date: dict[date, list[MentorAvailabilityOverride]] = {}
    for ov in mentor.availability_overrides.filter(date__gte=from_date, date__lte=to_date):
        overrides_by_date.setdefault(ov.date, []).append(ov)

    # Fetch existing scheduled sessions in the expanded UTC range
    range_start_utc = datetime.combine(from_date, datetime.min.time(), tzinfo=tz).astimezone(dt_timezone.utc) - timedelta(days=1)
    range_end_utc = datetime.combine(to_date, datetime.max.time(), tzinfo=tz).astimezone(dt_timezone.utc) + timedelta(days=1)

    sessions_qs = MentorSession.objects.filter(
        mentor=mentor,
        status='scheduled',
        start_time__lt=range_end_utc,
        end_time__gt=range_start_utc,
    )
    if exclude_session_id is not None:
        sessions_qs = sessions_qs.exclude(pk=exclude_session_id)

    booked_intervals = [
        (s.start_time.astimezone(dt_timezone.utc) - buffer_delta, s.end_time.astimezone(dt_timezone.utc) + buffer_delta)
        for s in sessions_qs
    ]

    slots: list[dict] = []
    seen_starts: set[datetime] = set()

    current = from_date
    while current <= to_date:
        day_overrides = overrides_by_date.get(current, [])
        full_day_blocked = any(
            ov.is_unavailable and ov.start_time is None and ov.end_time is None
            for ov in day_overrides
        )
        if full_day_blocked:
            current += timedelta(days=1)
            continue

        # Collect (start_time, end_time, duration_minutes) local windows
        windows: list[tuple] = [
            (r.start_time, r.end_time, r.slot_duration_minutes)
            for r in rules_by_day.get(current.weekday(), [])
        ]
        for ov in day_overrides:
            if not ov.is_unavailable and ov.start_time and ov.end_time:
                windows.append((ov.start_time, ov.end_time, mentor.default_session_duration_minutes))

        blocked_windows_utc = []
        for ov in day_overrides:
            if ov.is_unavailable and ov.start_time and ov.end_time:
                b_start = datetime.combine(current, ov.start_time, tzinfo=tz).astimezone(dt_timezone.utc)
                b_end = datetime.combine(current, ov.end_time, tzinfo=tz).astimezone(dt_timezone.utc)
                blocked_windows_utc.append((b_start, b_end))

        for w_start, w_end, duration_mins in windows:
            cursor_local = datetime.combine(current, w_start, tzinfo=tz)
            limit_local = datetime.combine(current, w_end, tzinfo=tz)
            step = timedelta(minutes=duration_mins)

            while cursor_local + step <= limit_local:
                slot_start_utc = cursor_local.astimezone(dt_timezone.utc)
                slot_end_utc = (cursor_local + step).astimezone(dt_timezone.utc)
                cursor_local += step

                if slot_start_utc <= now_utc:
                    continue
                if slot_start_utc in seen_starts:
                    continue
                if any(_overlaps(slot_start_utc, slot_end_utc, bs, be) for bs, be in blocked_windows_utc):
                    continue
                if any(_overlaps(slot_start_utc, slot_end_utc, bs, be) for bs, be in booked_intervals):
                    continue

                seen_starts.add(slot_start_utc)
                slots.append({
                    'start_time': slot_start_utc,
                    'end_time': slot_end_utc,
                    'duration_minutes': duration_mins,
                })

        current += timedelta(days=1)

    slots.sort(key=lambda s: s['start_time'])
    return slots


def is_slot_available(
    mentor: MentorProfile,
    start_time: datetime,
    end_time: datetime,
    *,
    now: datetime | None = None,
    exclude_session_id: int | None = None,
) -> bool:
    """Return True iff the exact (start_time, end_time) matches an open bookable slot for `mentor`."""
    tz = _mentor_tz(mentor)
    start_utc = start_time.astimezone(dt_timezone.utc)
    end_utc = end_time.astimezone(dt_timezone.utc)
    local_day = start_utc.astimezone(tz).date()

    # Check a 1-day window around the local date to handle midnight-spanning edge cases cleanly
    open_slots = compute_open_slots(
        mentor,
        local_day - timedelta(days=1),
        local_day + timedelta(days=1),
        now=now,
        exclude_session_id=exclude_session_id,
    )
    return any(
        s['start_time'] == start_utc and s['end_time'] == end_utc
        for s in open_slots
    )
