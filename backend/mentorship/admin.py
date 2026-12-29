# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib import admin

from .models import (
    MentorAvailabilityOverride,
    MentorAvailabilityRule,
    MentorProfile,
    MentorSession,
    StudentCalendarToken,
)


class MentorAvailabilityRuleInline(admin.TabularInline):
    model = MentorAvailabilityRule
    extra = 1


class MentorAvailabilityOverrideInline(admin.TabularInline):
    model = MentorAvailabilityOverride
    extra = 0


@admin.register(MentorProfile)
class MentorProfileAdmin(admin.ModelAdmin):
    list_display = ('display_name', 'user', 'timezone', 'default_session_duration_minutes', 'is_active')
    list_filter = ('is_active', 'timezone', 'cohorts')
    search_fields = ('user__email', 'user__first_name', 'user__last_name', 'headline')
    filter_horizontal = ('cohorts',)
    readonly_fields = ('calendar_feed_token', 'created_at', 'updated_at')
    inlines = [MentorAvailabilityRuleInline, MentorAvailabilityOverrideInline]


@admin.register(MentorSession)
class MentorSessionAdmin(admin.ModelAdmin):
    list_display = ('topic', 'mentor', 'student', 'cohort', 'start_time', 'status', 'student_rating')
    list_filter = ('status', 'cohort', 'mentor')
    search_fields = ('topic', 'student__email', 'mentor__user__email')
    readonly_fields = ('calendar_uid', 'ics_sequence', 'reminder_24h_sent_at', 'reminder_1h_sent_at', 'created_at', 'updated_at')


@admin.register(StudentCalendarToken)
class StudentCalendarTokenAdmin(admin.ModelAdmin):
    list_display = ('user', 'token', 'created_at')
    search_fields = ('user__email',)
    readonly_fields = ('token', 'created_at')
