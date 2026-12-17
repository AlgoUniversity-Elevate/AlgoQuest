# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib import admin
from import_export import resources
from import_export.admin import ImportExportModelAdmin

from .models import WebhookEvent


class WebhookEventResource(resources.ModelResource):
    class Meta:
        model = WebhookEvent
        fields = (
            'id',
            'event_id',
            'event_type',
            'status',
            'attempts',
            'alert_sent',
            'last_error',
            'received_at',
            'processed_at',
        )
        export_order = fields


@admin.register(WebhookEvent)
class WebhookEventAdmin(ImportExportModelAdmin):
    resource_class = WebhookEventResource
    list_display = [
        'event_id',
        'event_type',
        'status',
        'attempts',
        'alert_sent',
        'received_at',
        'processed_at',
    ]
    list_filter = ['status', 'event_type', 'alert_sent']
    search_fields = ['event_id', 'event_type', 'last_error']
    ordering = ['-received_at']
    readonly_fields = ['received_at', 'updated_at', 'processed_at']
