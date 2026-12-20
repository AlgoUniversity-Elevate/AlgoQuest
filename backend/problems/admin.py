# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib import admin

from .models import Problem, ProblemSheet, ProblemSheetItem, ProblemSolve, Submission, TestCase


class TestCaseInline(admin.TabularInline):
    model = TestCase
    extra = 1
    fields = ('order', 'is_sample', 'input_data', 'expected_output', 'explanation')


@admin.register(Problem)
class ProblemAdmin(admin.ModelAdmin):
    list_display = ('title', 'cohort', 'difficulty', 'points', 'time_limit_ms', 'is_published', 'order')
    list_filter = ('cohort', 'difficulty', 'is_published')
    search_fields = ('title', 'slug', 'statement')
    prepopulated_fields = {'slug': ('title',)}
    inlines = [TestCaseInline]
    actions = ['publish', 'unpublish']

    @admin.action(description='Publish selected problems')
    def publish(self, request, queryset):
        self.message_user(request, f'{queryset.update(is_published=True)} published.')

    @admin.action(description='Unpublish selected problems')
    def unpublish(self, request, queryset):
        self.message_user(request, f'{queryset.update(is_published=False)} unpublished.')


class ProblemSheetItemInline(admin.TabularInline):
    model = ProblemSheetItem
    extra = 1
    autocomplete_fields = ()


@admin.register(ProblemSheet)
class ProblemSheetAdmin(admin.ModelAdmin):
    list_display = ('title', 'cohort', 'lesson', 'due_at', 'is_published', 'order')
    list_filter = ('cohort', 'is_published')
    search_fields = ('title', 'slug')
    prepopulated_fields = {'slug': ('title',)}
    inlines = [ProblemSheetItemInline]


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'user',
        'problem',
        'language',
        'verdict',
        'passed_tests',
        'total_tests',
        'execution_time_ms',
        'plagiarism_status',
        'plagiarism_score',
        'created_at',
    )
    list_filter = ('verdict', 'language', 'plagiarism_status', 'problem__cohort')
    search_fields = ('user__email', 'problem__title', 'problem__slug')
    readonly_fields = (
        'problem',
        'user',
        'language',
        'code',
        'verdict',
        'passed_tests',
        'total_tests',
        'execution_time_ms',
        'error_message',
        'test_results',
        'plagiarism_status',
        'plagiarism_score',
        'plagiarism_meta',
        'created_at',
    )

    def has_add_permission(self, request):
        return False


@admin.register(ProblemSolve)
class ProblemSolveAdmin(admin.ModelAdmin):
    list_display = ('user', 'problem', 'points_awarded', 'solved_at')
    list_filter = ('problem__cohort', 'problem__difficulty')
    search_fields = ('user__email', 'problem__title')
    readonly_fields = ('user', 'problem', 'first_submission', 'points_awarded', 'solved_at')

    def has_add_permission(self, request):
        return False
