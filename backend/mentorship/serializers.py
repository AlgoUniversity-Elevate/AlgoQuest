# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from rest_framework import serializers

from .calendar_utils import build_google_calendar_url
from .models import (
    MentorAvailabilityOverride,
    MentorAvailabilityRule,
    MentorProfile,
    MentorSession,
)


class MentorAvailabilityRuleSerializer(serializers.ModelSerializer):
    day_label = serializers.CharField(source='get_day_of_week_display', read_only=True)

    class Meta:
        model = MentorAvailabilityRule
        fields = [
            'id',
            'day_of_week',
            'day_label',
            'start_time',
            'end_time',
            'slot_duration_minutes',
            'is_active',
        ]

    def validate(self, attrs):
        start_time = attrs.get('start_time')
        end_time = attrs.get('end_time')
        duration = attrs.get('slot_duration_minutes', 30)
        if start_time and end_time and end_time <= start_time:
            raise serializers.ValidationError({'end_time': 'End time must be after start time.'})
        if duration < 15 or duration > 180:
            raise serializers.ValidationError(
                {'slot_duration_minutes': 'Slot duration must be between 15 and 180 minutes.'}
            )
        return attrs


class MentorAvailabilityOverrideSerializer(serializers.ModelSerializer):
    class Meta:
        model = MentorAvailabilityOverride
        fields = [
            'id',
            'date',
            'is_unavailable',
            'start_time',
            'end_time',
            'reason',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def validate(self, attrs):
        start_time = attrs.get('start_time')
        end_time = attrs.get('end_time')
        is_unavailable = attrs.get('is_unavailable', True)
        if (start_time is None) != (end_time is None):
            raise serializers.ValidationError('Both start_time and end_time must be provided together.')
        if start_time and end_time and end_time <= start_time:
            raise serializers.ValidationError({'end_time': 'End time must be after start time.'})
        if not is_unavailable and not (start_time and end_time):
            raise serializers.ValidationError('Extra availability overrides require start_time and end_time.')
        return attrs


class MentorProfileSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source='display_name', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)
    avatar = serializers.CharField(source='avatar_url', read_only=True)
    cohort_slugs = serializers.SerializerMethodField()
    availability_rules = MentorAvailabilityRuleSerializer(many=True, read_only=True)

    class Meta:
        model = MentorProfile
        fields = [
            'id',
            'name',
            'email',
            'avatar',
            'headline',
            'bio',
            'expertise_tags',
            'timezone',
            'default_session_duration_minutes',
            'buffer_minutes',
            'meeting_url',
            'cohort_slugs',
            'availability_rules',
            'is_active',
        ]

    def get_cohort_slugs(self, obj):
        return list(obj.cohorts.values_list('slug', flat=True))


class MentorSessionSerializer(serializers.ModelSerializer):
    mentor_id = serializers.IntegerField(source='mentor.id', read_only=True)
    mentor_name = serializers.CharField(source='mentor.display_name', read_only=True)
    mentor_email = serializers.EmailField(source='mentor.user.email', read_only=True)
    mentor_avatar = serializers.CharField(source='mentor.avatar_url', read_only=True)
    mentor_headline = serializers.CharField(source='mentor.headline', read_only=True)

    student_id = serializers.IntegerField(source='student.id', read_only=True)
    student_name = serializers.SerializerMethodField()
    student_email = serializers.EmailField(source='student.email', read_only=True)

    cohort_slug = serializers.CharField(source='cohort.slug', read_only=True)
    cohort_name = serializers.CharField(source='cohort.name', read_only=True)

    google_calendar_url = serializers.SerializerMethodField()
    ics_url = serializers.SerializerMethodField()

    class Meta:
        model = MentorSession
        fields = [
            'id',
            'mentor_id',
            'mentor_name',
            'mentor_email',
            'mentor_avatar',
            'mentor_headline',
            'student_id',
            'student_name',
            'student_email',
            'cohort_slug',
            'cohort_name',
            'start_time',
            'end_time',
            'status',
            'topic',
            'student_agenda',
            'meeting_url',
            'calendar_uid',
            'ics_sequence',
            'mentor_notes',
            'student_notes',
            'action_items',
            'student_rating',
            'student_feedback',
            'feedback_submitted_at',
            'cancellation_reason',
            'rescheduled_from',
            'google_calendar_url',
            'ics_url',
            'created_at',
            'updated_at',
        ]

    def get_student_name(self, obj):
        full = f'{obj.student.first_name} {obj.student.last_name}'.strip()
        return full or obj.student.username or obj.student.email

    def get_google_calendar_url(self, obj):
        return build_google_calendar_url(obj)

    def get_ics_url(self, obj):
        return f'/api/mentorship/sessions/{obj.id}/ics'


class BookSessionInputSerializer(serializers.Serializer):
    mentor_id = serializers.IntegerField()
    cohort_slug = serializers.SlugField()
    start_time = serializers.DateTimeField()
    end_time = serializers.DateTimeField()
    topic = serializers.CharField(max_length=200)
    student_agenda = serializers.CharField(required=False, allow_blank=True, default='')

    def validate(self, attrs):
        if attrs['end_time'] <= attrs['start_time']:
            raise serializers.ValidationError({'end_time': 'End time must be after start time.'})
        attrs['topic'] = attrs['topic'].strip()
        if not attrs['topic']:
            raise serializers.ValidationError({'topic': 'Topic is required.'})
        return attrs


class RescheduleSessionInputSerializer(serializers.Serializer):
    start_time = serializers.DateTimeField()
    end_time = serializers.DateTimeField()

    def validate(self, attrs):
        if attrs['end_time'] <= attrs['start_time']:
            raise serializers.ValidationError({'end_time': 'End time must be after start time.'})
        return attrs


class CancelSessionInputSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=300, required=False, allow_blank=True, default='')


class SessionNotesInputSerializer(serializers.Serializer):
    student_notes = serializers.CharField(required=False, allow_blank=True)
    mentor_notes = serializers.CharField(required=False, allow_blank=True)
    action_items = serializers.ListField(
        child=serializers.CharField(max_length=300),
        required=False,
    )
    status = serializers.ChoiceField(
        choices=[('scheduled', 'Scheduled'), ('completed', 'Completed'), ('no_show', 'No Show')],
        required=False,
    )


class SessionFeedbackInputSerializer(serializers.Serializer):
    rating = serializers.IntegerField(min_value=1, max_value=5)
    feedback = serializers.CharField(required=False, allow_blank=True, default='')
