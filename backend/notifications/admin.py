# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib import admin

from .models import Notification, NotificationPreference


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('id', 'recipient', 'notification_type', 'title', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read', 'created_at')
    search_fields = ('recipient__email', 'title', 'body')
    readonly_fields = ('created_at', 'read_at')
    ordering = ('-created_at',)


@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'notification_type',
        'in_app_enabled',
        'email_enabled',
        'push_enabled',
        'whatsapp_enabled',
        'updated_at',
    )
    list_filter = ('notification_type', 'in_app_enabled', 'email_enabled')
    search_fields = ('user__email',)
