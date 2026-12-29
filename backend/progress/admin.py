# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib import admin
from users.admin_mixins import CohortScopedAdminMixin
from .models import LessonProgress, MCQAttempt, UserStreak, DailyActivity


@admin.register(LessonProgress)
class LessonProgressAdmin(CohortScopedAdminMixin, admin.ModelAdmin):
    cohort_lookup = 'lesson__module__cohort_id'
    list_display = ['user', 'lesson', 'completed', 'completed_at']
    list_filter = ['completed']
    search_fields = ['user__email', 'lesson__title']


@admin.register(MCQAttempt)
class MCQAttemptAdmin(CohortScopedAdminMixin, admin.ModelAdmin):
    cohort_lookup = 'lesson__module__cohort_id'
    list_display = ['user', 'lesson', 'score', 'total', 'attempted_at']
    search_fields = ['user__email', 'lesson__title']


@admin.register(UserStreak)
class UserStreakAdmin(admin.ModelAdmin):
    list_display = ['user', 'current_streak', 'longest_streak', 'total_active_days', 'last_active_date']
    search_fields = ['user__email']


@admin.register(DailyActivity)
class DailyActivityAdmin(admin.ModelAdmin):
    list_display = ['user', 'date', 'lessons_completed', 'minutes_spent']
    list_filter = ['date']
    search_fields = ['user__email']
