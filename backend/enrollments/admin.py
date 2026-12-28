# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib import admin
from import_export import resources
from import_export.admin import ImportExportModelAdmin
from .models import Enrollment, Refund


class EnrollmentResource(resources.ModelResource):
    class Meta:
        model = Enrollment
        fields = ('id', 'user', 'cohort', 'payment_id', 'order_id', 'amount',
                  'status', 'enrolled_at', 'expires_at')
        export_order = fields


@admin.register(Enrollment)
class EnrollmentAdmin(ImportExportModelAdmin):
    resource_class = EnrollmentResource
    list_display = ['user', 'cohort', 'status', 'amount', 'enrolled_at']
    list_filter = ['status', 'cohort']
    search_fields = ['user__email', 'cohort__name', 'payment_id', 'order_id']
    ordering = ['-enrolled_at']
    raw_id_fields = ['user', 'cohort']


@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    """Read-only audit view; approve/reject through the API so Razorpay is called."""
    list_display = ['id', 'user', 'enrollment', 'amount', 'status', 'requested_at', 'reviewed_by', 'reviewed_at']
    list_filter = ['status']
    search_fields = ['user__email', 'razorpay_refund_id']
    readonly_fields = [f.name for f in Refund._meta.fields]

    def has_add_permission(self, request):
        return False
