# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib import admin
from .models import LessonProgress, MCQAttempt, UserStreak, DailyActivity, BookmarkedLesson


@admin.register(LessonProgress)
class LessonProgressAdmin(admin.ModelAdmin):
    list_display = ['user', 'lesson', 'completed', 'completed_at']
    list_filter = ['completed']
    search_fields = ['user__email', 'lesson__title']


@admin.register(MCQAttempt)
class MCQAttemptAdmin(admin.ModelAdmin):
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
    @admin.register(BookmarkedLesson)
    class BookmarkedLessonAdmin(admin.ModelAdmin):
     list_display = ['user', 'lesson', 'created_at']
    search_fields = ['user__email', 'lesson__title']
    raw_id_fields = ['user', 'lesson']