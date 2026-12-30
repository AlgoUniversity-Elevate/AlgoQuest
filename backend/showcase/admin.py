# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib import admin
from django.utils import timezone
from users.admin_mixins import CohortScopedAdminMixin
from users.rbac import can_leave_showcase_feedback
from .models import ProjectSubmission, ProjectFeedback


class ProjectFeedbackInline(admin.TabularInline):
    model = ProjectFeedback
    extra = 1
    readonly_fields = ['author', 'created_at']
    fields = ['author', 'content', 'created_at']

    def has_add_permission(self, request, obj=None):
        return can_leave_showcase_feedback(request.user, obj.cohort if obj else None)


def approve_and_add_to_wall(modeladmin, request, queryset):
    updated = queryset.update(
        status=ProjectSubmission.STATUS_APPROVED,
        reviewed_at=timezone.now(),
        reviewed_by=request.user,
    )
    modeladmin.message_user(request, f'{updated} project(s) approved and added to the wall.')

approve_and_add_to_wall.short_description = 'Approve & add to wall'


def reject_submissions(modeladmin, request, queryset):
    updated = queryset.update(
        status=ProjectSubmission.STATUS_REJECTED,
        reviewed_at=timezone.now(),
        reviewed_by=request.user,
    )
    modeladmin.message_user(request, f'{updated} project(s) rejected.')

reject_submissions.short_description = 'Reject submissions'


@admin.register(ProjectSubmission)
class ProjectSubmissionAdmin(CohortScopedAdminMixin, admin.ModelAdmin):
    cohort_lookup = 'cohort_id'
    list_display = ['project_title', 'name', 'github_id', 'cohort', 'status', 'submitted_at', 'reviewed_by']
    list_filter = ['status', 'cohort', 'submitted_at']
    search_fields = ['project_title', 'name', 'github_id', 'email']
    readonly_fields = ['user', 'submitted_at', 'reviewed_at', 'reviewed_by']
    actions = [approve_and_add_to_wall, reject_submissions]
    inlines = [ProjectFeedbackInline]
    fieldsets = (
        ('Submission Info', {
            'fields': ('user', 'status', 'submitted_at', 'reviewed_at', 'reviewed_by'),
        }),
        ('Project Details', {
            'fields': ('project_title', 'short_description', 'tech_stack', 'cohort'),
        }),
        ('Submitter Info', {
            'fields': ('name', 'email', 'github_id'),
        }),
        ('Links', {
            'fields': ('project_github_url', 'demo_video_link'),
        }),
    )
