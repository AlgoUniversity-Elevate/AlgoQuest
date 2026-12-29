# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import csv

from django.contrib import admin
from django.http import HttpResponse

from .models import LedgerEntry, Order, Payment, Refund, WebhookEvent

_CSV_FORMULA_PREFIXES = ('=', '+', '-', '@', '\t', '\r')


def _safe_csv_cell(value):
    """Neutralize spreadsheet formula injection when exporting strings to CSV."""
    if value is None:
        return ''
    if isinstance(value, str) and value.startswith(_CSV_FORMULA_PREFIXES):
        return f"'{value}"
    return value


def _csv_response(filename, headers, rows):
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    writer = csv.writer(response)
    writer.writerow(headers)
    for row in rows:
        writer.writerow([_safe_csv_cell(cell) for cell in row])
    return response


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    can_delete = False
    show_change_link = True
    fields = ('razorpay_payment_id', 'status', 'amount', 'currency', 'method', 'signature_verified', 'captured_at')
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


class RefundInline(admin.TabularInline):
    model = Refund
    extra = 0
    can_delete = False
    show_change_link = True
    fields = ('razorpay_refund_id', 'status', 'amount', 'currency', 'reason', 'processed_at')
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


class LedgerEntryInline(admin.TabularInline):
    model = LedgerEntry
    extra = 0
    can_delete = False
    show_change_link = True
    fields = ('occurred_at', 'entry_type', 'direction', 'amount', 'currency', 'description')
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'razorpay_order_id', 'user_email', 'cohort', 'amount',
        'currency', 'status', 'source', 'created_at',
    )
    list_filter = ('status', 'cohort', 'source', 'currency', 'created_at')
    search_fields = ('razorpay_order_id', 'user_email', 'user__email', 'receipt', 'payments__razorpay_payment_id')
    list_select_related = ('user', 'cohort', 'pricing_plan', 'enrollment')
    raw_id_fields = ('user', 'cohort', 'pricing_plan', 'enrollment')
    readonly_fields = ('id', 'created_at', 'updated_at')
    date_hierarchy = 'created_at'
    ordering = ('-created_at',)
    inlines = (PaymentInline, LedgerEntryInline)
    actions = ('export_orders_csv',)

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.action(description='Export selected orders as CSV')
    def export_orders_csv(self, request, queryset):
        qs = queryset.select_related('user', 'cohort', 'pricing_plan', 'enrollment')
        headers = [
            'id', 'razorpay_order_id', 'receipt', 'user_email', 'cohort',
            'amount', 'currency', 'status', 'source', 'enrollment_id', 'created_at',
        ]
        rows = (
            [
                order.id,
                order.razorpay_order_id or '',
                order.receipt,
                order.user_email or (order.user.email if order.user_id else ''),
                order.cohort.name if order.cohort_id else '',
                order.amount,
                order.currency,
                order.status,
                order.source,
                order.enrollment_id or '',
                order.created_at.isoformat() if order.created_at else '',
            ]
            for order in qs
        )
        return _csv_response('payment_orders.csv', headers, rows)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        'razorpay_payment_id', 'razorpay_order_id', 'payer_email', 'cohort',
        'amount', 'currency', 'status', 'method', 'signature_verified', 'captured_at',
    )
    list_filter = ('status', 'cohort', 'source', 'signature_verified', 'currency', 'created_at')
    search_fields = ('razorpay_payment_id', 'razorpay_order_id', 'payer_email', 'user__email', 'order__razorpay_order_id')
    list_select_related = ('order', 'user', 'cohort')
    raw_id_fields = ('order', 'user', 'cohort')
    readonly_fields = ('id', 'created_at', 'updated_at')
    date_hierarchy = 'created_at'
    ordering = ('-created_at',)
    inlines = (RefundInline, LedgerEntryInline)
    actions = ('export_payments_csv',)

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.action(description='Export selected payments as CSV')
    def export_payments_csv(self, request, queryset):
        qs = queryset.select_related('order', 'user', 'cohort')
        headers = [
            'id', 'razorpay_payment_id', 'razorpay_order_id', 'payer_email', 'cohort',
            'amount', 'currency', 'fee', 'tax', 'status', 'method',
            'signature_verified', 'source', 'captured_at', 'created_at',
        ]
        rows = (
            [
                payment.id,
                payment.razorpay_payment_id or '',
                payment.razorpay_order_id,
                payment.payer_email or (payment.user.email if payment.user_id else ''),
                payment.cohort.name if payment.cohort_id else '',
                payment.amount,
                payment.currency,
                payment.fee,
                payment.tax,
                payment.status,
                payment.method,
                payment.signature_verified,
                payment.source,
                payment.captured_at.isoformat() if payment.captured_at else '',
                payment.created_at.isoformat() if payment.created_at else '',
            ]
            for payment in qs
        )
        return _csv_response('payments.csv', headers, rows)


@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    list_display = (
        'razorpay_refund_id', 'payment', 'amount', 'currency',
        'status', 'initiated_by', 'processed_at', 'created_at',
    )
    list_filter = ('status', 'payment__cohort', 'currency', 'created_at')
    search_fields = (
        'razorpay_refund_id',
        'payment__razorpay_payment_id',
        'payment__payer_email',
        'payment__user__email',
    )
    list_select_related = ('payment', 'payment__cohort', 'initiated_by')
    raw_id_fields = ('payment', 'initiated_by')
    readonly_fields = ('id', 'created_at', 'updated_at')
    date_hierarchy = 'created_at'
    ordering = ('-created_at',)
    actions = ('export_refunds_csv',)

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.action(description='Export selected refunds as CSV')
    def export_refunds_csv(self, request, queryset):
        qs = queryset.select_related('payment', 'payment__cohort', 'payment__user', 'initiated_by')
        headers = [
            'id', 'razorpay_refund_id', 'razorpay_payment_id', 'payer_email',
            'cohort', 'amount', 'currency', 'status', 'reason',
            'initiated_by', 'processed_at', 'created_at',
        ]
        rows = (
            [
                refund.id,
                refund.razorpay_refund_id or '',
                refund.payment.razorpay_payment_id or '',
                refund.payment.payer_email or (refund.payment.user.email if refund.payment.user_id else ''),
                refund.payment.cohort.name if refund.payment.cohort_id else '',
                refund.amount,
                refund.currency,
                refund.status,
                refund.reason,
                refund.initiated_by.email if refund.initiated_by_id else '',
                refund.processed_at.isoformat() if refund.processed_at else '',
                refund.created_at.isoformat() if refund.created_at else '',
            ]
            for refund in qs
        )
        return _csv_response('payment_refunds.csv', headers, rows)


@admin.register(WebhookEvent)
class WebhookEventAdmin(admin.ModelAdmin):
    list_display = (
        'event_id', 'provider', 'event_type', 'status',
        'signature_verified', 'received_at', 'processed_at',
    )
    list_filter = ('status', 'event_type', 'provider', 'signature_verified', 'received_at')
    search_fields = (
        'event_id',
        'event_type',
        'payment__razorpay_payment_id',
        'order__razorpay_order_id',
        'payment__payer_email',
    )
    list_select_related = ('order', 'payment', 'refund')
    readonly_fields = [f.name for f in WebhookEvent._meta.fields]
    date_hierarchy = 'received_at'
    ordering = ('-received_at',)
    actions = ('export_webhook_events_csv',)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.action(description='Export selected webhook events as CSV')
    def export_webhook_events_csv(self, request, queryset):
        qs = queryset.select_related('order', 'payment', 'refund')
        headers = [
            'id', 'provider', 'event_id', 'event_type', 'status',
            'signature_verified', 'order_id', 'payment_id', 'refund_id',
            'error_message', 'received_at', 'processed_at',
        ]
        rows = (
            [
                event.id,
                event.provider,
                event.event_id,
                event.event_type,
                event.status,
                event.signature_verified,
                event.order_id or '',
                event.payment_id or '',
                event.refund_id or '',
                event.error_message,
                event.received_at.isoformat() if event.received_at else '',
                event.processed_at.isoformat() if event.processed_at else '',
            ]
            for event in qs
        )
        return _csv_response('payment_webhook_events.csv', headers, rows)


@admin.register(LedgerEntry)
class LedgerEntryAdmin(admin.ModelAdmin):
    list_display = (
        'occurred_at', 'entry_type', 'direction', 'amount',
        'currency', 'cohort', 'user', 'description',
    )
    list_filter = ('entry_type', 'direction', 'cohort', 'currency', 'occurred_at')
    search_fields = (
        'idempotency_key',
        'description',
        'payment__razorpay_payment_id',
        'order__razorpay_order_id',
        'refund__razorpay_refund_id',
        'user__email',
        'payment__payer_email',
    )
    list_select_related = ('order', 'payment', 'refund', 'user', 'cohort', 'created_by')
    readonly_fields = [f.name for f in LedgerEntry._meta.fields]
    date_hierarchy = 'occurred_at'
    ordering = ('-occurred_at', '-created_at')
    actions = ('export_ledger_csv',)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.action(description='Export selected ledger entries as CSV')
    def export_ledger_csv(self, request, queryset):
        qs = queryset.select_related('order', 'payment', 'refund', 'user', 'cohort')
        headers = [
            'id', 'occurred_at', 'entry_type', 'direction', 'amount', 'currency',
            'user_email', 'cohort', 'razorpay_order_id', 'razorpay_payment_id',
            'razorpay_refund_id', 'description', 'idempotency_key',
        ]
        rows = (
            [
                entry.id,
                entry.occurred_at.isoformat() if entry.occurred_at else '',
                entry.entry_type,
                entry.direction,
                entry.amount,
                entry.currency,
                entry.user.email if entry.user_id else '',
                entry.cohort.name if entry.cohort_id else '',
                entry.order.razorpay_order_id if entry.order_id and entry.order.razorpay_order_id else '',
                entry.payment.razorpay_payment_id if entry.payment_id and entry.payment.razorpay_payment_id else '',
                entry.refund.razorpay_refund_id if entry.refund_id and entry.refund.razorpay_refund_id else '',
                entry.description,
                entry.idempotency_key,
            ]
            for entry in qs
        )
        return _csv_response('payment_ledger.csv', headers, rows)
