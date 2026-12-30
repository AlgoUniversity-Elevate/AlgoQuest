# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib import admin

from .models import Order, WebhookEvent


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'user', 'cohort', 'plan_id', 'amount', 'currency',
        'status', 'created_at', 'paid_at',
    )
    list_filter = ('status', 'currency', 'cohort')
    search_fields = (
        'user__email', 'cohort__name', 'provider_order_id', 'provider_payment_id',
    )
    ordering = ('-created_at',)
    raw_id_fields = ('user', 'cohort')
    readonly_fields = ('id', 'created_at', 'paid_at')


@admin.register(WebhookEvent)
class WebhookEventAdmin(admin.ModelAdmin):
    list_display = (
        'event_id', 'event_type', 'status', 'received_at', 'processed_at',
    )
    list_filter = ('status', 'event_type')
    search_fields = ('event_id', 'event_type')
    ordering = ('-received_at',)
    readonly_fields = (
        'event_id', 'event_type', 'payload', 'status', 'received_at', 'processed_at',
    )
