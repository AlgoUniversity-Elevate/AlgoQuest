# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib import admin
from import_export import resources
from import_export.admin import ImportExportModelAdmin
from users.admin_mixins import CohortScopedAdminMixin
from .models import Enrollment


class EnrollmentResource(resources.ModelResource):
    class Meta:
        model = Enrollment
        fields = ('id', 'user', 'cohort', 'payment_id', 'order_id', 'amount',
                  'status', 'enrolled_at', 'expires_at')
        export_order = fields


@admin.register(Enrollment)
class EnrollmentAdmin(CohortScopedAdminMixin, ImportExportModelAdmin):
    cohort_lookup = 'cohort_id'
    resource_class = EnrollmentResource
    list_display = ['user', 'cohort', 'status', 'amount', 'enrolled_at']
    list_filter = ['status', 'cohort']
    search_fields = ['user__email', 'cohort__name', 'payment_id', 'order_id']
    ordering = ['-enrolled_at']
    raw_id_fields = ['user', 'cohort']
