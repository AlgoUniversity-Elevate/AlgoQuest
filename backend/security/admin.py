# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib import admin
from users.admin_mixins import PlatformAdminOnlyMixin
from .models import SecurityEvent


@admin.register(SecurityEvent)
class SecurityEventAdmin(PlatformAdminOnlyMixin, admin.ModelAdmin):
    list_display = ('user', 'event_type', 'cohort_slug', 'lesson_id', 'timestamp', 'ip_address')
    list_filter = ('event_type', 'cohort_slug', 'timestamp')
    search_fields = ('user__email', 'user__first_name', 'user__last_name', 'cohort_slug')
    readonly_fields = (
        'user', 'event_type', 'lesson_id', 'cohort_slug',
        'timestamp', 'ip_address', 'user_agent', 'metadata',
    )
    ordering = ['-timestamp']
    date_hierarchy = 'timestamp'
