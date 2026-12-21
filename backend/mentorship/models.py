# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import uuid
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class MentorProfile(models.Model):
    """A mentor available for 1:1 cohort sessions."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='mentor_profile',
    )
    instructor = models.OneToOneField(
        'content.Instructor',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='mentor_profile',
    )
    cohorts = models.ManyToManyField(
        'cohorts.Cohort',
        blank=True,
        related_name='mentorship_mentors',
        help_text='Cohorts whose enrolled students can book 1:1 sessions with this mentor.',
    )
    headline = models.CharField(max_length=150, blank=True)
    bio = models.TextField(blank=True)
    expertise_tags = models.JSONField(default=list, blank=True)
    timezone = models.CharField(max_length=64, default='Asia/Kolkata')
    default_session_duration_minutes = models.PositiveSmallIntegerField(default=30)
    buffer_minutes = models.PositiveSmallIntegerField(default=10)
    meeting_url = models.URLField(
        blank=True,
        help_text='Default video call link (Google Meet, Zoom, etc.) used for booked sessions.',
    )
    calendar_feed_token = models.UUIDField(default=uuid.uuid4, unique=True, db_index=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'mentorship_mentor_profiles'
        ordering = ['user__first_name', 'user__email']

    def clean(self):
        super().clean()
        try:
            ZoneInfo(self.timezone)
        except (ZoneInfoNotFoundError, KeyError) as exc:
            raise ValidationError({'timezone': f'Invalid IANA timezone: {self.timezone}'}) from exc
        if self.default_session_duration_minutes < 15 or self.default_session_duration_minutes > 180:
            raise ValidationError(
                {'default_session_duration_minutes': 'Session duration must be between 15 and 180 minutes.'}
            )
        if self.buffer_minutes > 120:
            raise ValidationError({'buffer_minutes': 'Buffer cannot exceed 120 minutes.'})

    @property
    def display_name(self):
        if self.instructor and self.instructor.name:
            return self.instructor.name
        full_name = f'{self.user.first_name} {self.user.last_name}'.strip()
        return full_name or self.user.username or self.user.email

    @property
    def avatar_url(self):
        if self.instructor and self.instructor.image_url:
            return self.instructor.image_url
        return self.user.avatar or ''

    def __str__(self):
        return f'{self.display_name} ({self.user.email})'


class MentorAvailabilityRule(models.Model):
    """Recurring weekly availability window for a mentor (in the mentor's timezone)."""

    DAY_CHOICES = [
        (0, 'Monday'),
        (1, 'Tuesday'),
        (2, 'Wednesday'),
        (3, 'Thursday'),
        (4, 'Friday'),
        (5, 'Saturday'),
        (6, 'Sunday'),
    ]

    mentor = models.ForeignKey(
        MentorProfile,
        on_delete=models.CASCADE,
        related_name='availability_rules',
    )
    day_of_week = models.PositiveSmallIntegerField(choices=DAY_CHOICES)
    start_time = models.TimeField()
    end_time = models.TimeField()
    slot_duration_minutes = models.PositiveSmallIntegerField(default=30)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'mentorship_availability_rules'
        ordering = ['day_of_week', 'start_time']

    def clean(self):
        super().clean()
        if self.start_time and self.end_time and self.end_time <= self.start_time:
            raise ValidationError({'end_time': 'End time must be after start time.'})
        if self.slot_duration_minutes < 15 or self.slot_duration_minutes > 180:
            raise ValidationError(
                {'slot_duration_minutes': 'Slot duration must be between 15 and 180 minutes.'}
            )

    def __str__(self):
        day_label = dict(self.DAY_CHOICES).get(self.day_of_week, str(self.day_of_week))
        return f'{self.mentor.display_name}: {day_label} {self.start_time}-{self.end_time}'


class MentorAvailabilityOverride(models.Model):
    """Date-specific override: block out a full/partial day or add custom availability."""

    mentor = models.ForeignKey(
        MentorProfile,
        on_delete=models.CASCADE,
        related_name='availability_overrides',
    )
    date = models.DateField(db_index=True)
    is_unavailable = models.BooleanField(
        default=True,
        help_text='If True, blocks this date (or time window). If False, adds extra availability.',
    )
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True, blank=True)
    reason = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'mentorship_availability_overrides'
        ordering = ['date', 'start_time']

    def clean(self):
        super().clean()
        has_start = self.start_time is not None
        has_end = self.end_time is not None
        if has_start != has_end:
            raise ValidationError('Both start_time and end_time must be provided together.')
        if has_start and has_end and self.end_time <= self.start_time:
            raise ValidationError({'end_time': 'End time must be after start time.'})
        if not self.is_unavailable and not (has_start and has_end):
            raise ValidationError('Extra availability overrides require both start_time and end_time.')

    def __str__(self):
        kind = 'Blocked' if self.is_unavailable else 'Extra'
        window = f' {self.start_time}-{self.end_time}' if self.start_time and self.end_time else ' (full day)'
        return f'{self.mentor.display_name}: {kind} {self.date}{window}'


class MentorSession(models.Model):
    """A booked 1:1 mentorship session between a student and a mentor."""

    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('no_show', 'No Show'),
    ]

    mentor = models.ForeignKey(
        MentorProfile,
        on_delete=models.CASCADE,
        related_name='sessions',
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='mentor_sessions',
    )
    cohort = models.ForeignKey(
        'cohorts.Cohort',
        on_delete=models.CASCADE,
        related_name='mentor_sessions',
    )
    start_time = models.DateTimeField(db_index=True)
    end_time = models.DateTimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='scheduled', db_index=True)

    topic = models.CharField(max_length=200)
    student_agenda = models.TextField(blank=True)
    meeting_url = models.URLField(blank=True)

    # RFC 5545 calendar sync fields
    calendar_uid = models.UUIDField(default=uuid.uuid4, unique=True, db_index=True)
    ics_sequence = models.PositiveIntegerField(default=0)

    # Notes & post-session feedback
    mentor_notes = models.TextField(blank=True)
    student_notes = models.TextField(blank=True)
    action_items = models.JSONField(default=list, blank=True)
    student_rating = models.PositiveSmallIntegerField(null=True, blank=True)
    student_feedback = models.TextField(blank=True)
    feedback_submitted_at = models.DateTimeField(null=True, blank=True)

    # Reminder tracking
    reminder_24h_sent_at = models.DateTimeField(null=True, blank=True)
    reminder_1h_sent_at = models.DateTimeField(null=True, blank=True)

    # Cancellation & reschedule audit
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='cancelled_mentor_sessions',
    )
    cancellation_reason = models.CharField(max_length=300, blank=True)
    rescheduled_from = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='rescheduled_to',
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'mentorship_sessions'
        ordering = ['start_time']
        indexes = [
            models.Index(fields=['mentor', 'status', 'start_time']),
            models.Index(fields=['student', 'status', 'start_time']),
        ]

    def clean(self):
        super().clean()
        if self.start_time and self.end_time and self.end_time <= self.start_time:
            raise ValidationError({'end_time': 'End time must be after start time.'})
        if self.student_rating is not None and not (1 <= self.student_rating <= 5):
            raise ValidationError({'student_rating': 'Rating must be between 1 and 5.'})

    def __str__(self):
        return f'{self.student.email} ↔ {self.mentor.display_name} ({self.start_time.isoformat()})'


class StudentCalendarToken(models.Model):
    """Secret token enabling a student to subscribe to their 1:1 sessions via iCal feed."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='mentorship_calendar_token',
    )
    token = models.UUIDField(default=uuid.uuid4, unique=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'mentorship_student_calendar_tokens'

    def __str__(self):
        return f'Calendar token for {self.user.email}'
