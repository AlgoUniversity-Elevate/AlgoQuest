# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib import admin
from .models import SecurityEvent, AdminAuditLog


@admin.register(SecurityEvent)
class SecurityEventAdmin(admin.ModelAdmin):
    list_display = ('user', 'event_type', 'cohort_slug', 'lesson_id', 'timestamp', 'ip_address')
    list_filter = ('event_type', 'cohort_slug', 'timestamp')
    search_fields = ('user__email', 'user__first_name', 'user__last_name', 'cohort_slug')
    readonly_fields = (
        'user', 'event_type', 'lesson_id', 'cohort_slug',
        'timestamp', 'ip_address', 'user_agent', 'metadata',
    )
    ordering = ['-timestamp']
    date_hierarchy = 'timestamp'

@admin.register(AdminAuditLog)
class AdminAuditLogAdmin(admin.ModelAdmin):
    list_display = (
        'actor',
        'action',
        'object_repr',
        'content_type',
        'created_at',
    )

    list_filter = ('action', 'content_type', 'created_at')

    search_fields = (
        'actor__email',
        'object_repr',
        'object_id',
    )

    readonly_fields = (
        'actor',
        'action',
        'content_type',
        'object_id',
        'object_repr',
        'changes',
        'ip_address',
        'created_at',
    )

    ordering = ('-created_at',)
    date_hierarchy = 'created_at'
    
    def has_view_permission(self, request, obj=None):
        return super().has_view_permission(request, obj)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
