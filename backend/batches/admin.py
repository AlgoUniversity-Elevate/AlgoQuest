# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import csv
import io
import functools

from django.contrib import admin, messages
from django.contrib.auth import get_user_model
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.urls import path, reverse
from django.contrib.admin.helpers import ACTION_CHECKBOX_NAME

from .models import Batch, BatchEnrollment, BulkEnrollmentJob, BulkEnrollmentRow
from . import admin_bulk_views
from users.admin_mixins import CohortScopedAdminMixin

User = get_user_model()


# ---------------------------------------------------------------------------
# Existing admin action (unchanged)
# ---------------------------------------------------------------------------

def import_students_from_csv(modeladmin, request, queryset):
    """Admin action: import students into a batch via CSV upload."""
    if queryset.count() != 1:
        modeladmin.message_user(
            request,
            "Please select exactly one batch to import students into.",
            level=messages.ERROR,
        )
        return

    batch = queryset.first()

    if 'apply' in request.POST:
        csv_file = request.FILES.get('csv_file')
        if not csv_file:
            modeladmin.message_user(request, "No file uploaded.", level=messages.ERROR)
            return render(request, 'admin/batches/import_csv.html', {
                'batch': batch,
                'queryset': queryset,
                'action_checkbox_name': ACTION_CHECKBOX_NAME,
                'opts': modeladmin.model._meta,
                'title': f'Import students into {batch.name}',
                **modeladmin.admin_site.each_context(request),
            })

        enrolled = 0
        skipped_not_found = 0
        skipped_already_enrolled = 0

        try:
            decoded = csv_file.read().decode('utf-8-sig')  # utf-8-sig handles BOM from Excel
            reader = csv.DictReader(io.StringIO(decoded))
            for row in reader:
                email = row.get('email', '').strip()
                if not email:
                    continue
                notes = row.get('notes', '').strip()

                try:
                    user = User.objects.get(email=email)
                except User.DoesNotExist:
                    skipped_not_found += 1
                    continue

                if BatchEnrollment.objects.filter(user=user, batch=batch).exists():
                    skipped_already_enrolled += 1
                    continue

                BatchEnrollment.objects.create(
                    user=user,
                    batch=batch,
                    assigned_by=request.user,
                    notes=notes,
                )
                enrolled += 1
        except Exception as exc:
            modeladmin.message_user(request, f"Error reading CSV: {exc}", level=messages.ERROR)
            return render(request, 'admin/batches/import_csv.html', {
                'batch': batch,
                'queryset': queryset,
                'action_checkbox_name': ACTION_CHECKBOX_NAME,
                'opts': modeladmin.model._meta,
                'title': f'Import students into {batch.name}',
                **modeladmin.admin_site.each_context(request),
            })

        modeladmin.message_user(
            request,
            f"{enrolled} students enrolled, "
            f"{skipped_not_found} skipped (not found), "
            f"{skipped_already_enrolled} skipped (already enrolled).",
        )
        opts = modeladmin.model._meta
        return HttpResponseRedirect(
            reverse(f'admin:{opts.app_label}_{opts.model_name}_changelist')
        )

    return render(request, 'admin/batches/import_csv.html', {
        'batch': batch,
        'queryset': queryset,
        'action_checkbox_name': ACTION_CHECKBOX_NAME,
        'opts': modeladmin.model._meta,
        'title': f'Import students into {batch.name}',
        **modeladmin.admin_site.each_context(request),
    })


import_students_from_csv.short_description = "Import students from CSV"


# ---------------------------------------------------------------------------
# Batch admin (unchanged)
# ---------------------------------------------------------------------------

@admin.register(Batch)
class BatchAdmin(CohortScopedAdminMixin, admin.ModelAdmin):
    batch_lookup = 'id'
    list_display = ['name', 'cohort', 'start_date', 'end_date', 'is_active', 'student_count']
    list_filter = ['cohort', 'is_active']
    search_fields = ['name', 'cohort__name']
    actions = [import_students_from_csv]

    def student_count(self, obj):
        return obj.enrollments.count()
    student_count.short_description = 'Students'


# ---------------------------------------------------------------------------
# BatchEnrollment admin — adds Bulk Enroll feature
# ---------------------------------------------------------------------------

@admin.register(BatchEnrollment)
class BatchEnrollmentAdmin(CohortScopedAdminMixin, admin.ModelAdmin):
    batch_lookup = 'batch_id'
    list_display = ['user_email', 'batch_name', 'cohort_name', 'enrolled_at', 'assigned_by']
    list_filter = ['batch__cohort', 'batch']
    search_fields = ['user__email', 'batch__name']

    # Point to our minimal template override that adds the Bulk Enroll button
    change_list_template = 'admin/batches/batchenrollment/change_list.html'

    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'Email'
    user_email.admin_order_field = 'user__email'

    def batch_name(self, obj):
        return obj.batch.name
    batch_name.short_description = 'Batch'
    batch_name.admin_order_field = 'batch__name'

    def cohort_name(self, obj):
        return obj.batch.cohort.name
    cohort_name.short_description = 'Cohort'
    cohort_name.admin_order_field = 'batch__cohort__name'

    # ------------------------------------------------------------------
    # Custom URL registration
    # ------------------------------------------------------------------

    def get_urls(self):
        """
        Prepend bulk-enrollment admin URLs to the standard ModelAdmin URLs.

        Each view receives `admin_site` as a keyword argument so it can call
        admin_site.each_context(request) for proper admin chrome.  We use
        functools.partial to bind the admin_site without subclassing.
        """
        site = self.admin_site
        wrap = self._wrap_view  # standard Django admin view wrapper

        def make_view(view_fn):
            """Bind admin_site and wrap with admin's auth/csrf machinery."""
            bound = functools.partial(view_fn, admin_site=site)
            bound.__name__ = view_fn.__name__  # preserve name for URL reversing
            return wrap(bound)

        custom_urls = [
            path(
                'bulk-enroll/',
                make_view(admin_bulk_views.bulk_enroll_upload),
                name='batches_bulk_enroll_upload',
            ),
            path(
                'bulk-enroll/sample.csv',
                make_view(admin_bulk_views.bulk_enroll_sample_csv),
                name='batches_bulk_enroll_sample_csv',
            ),
            path(
                'bulk-enroll/<uuid:job_id>/preview/',
                make_view(admin_bulk_views.bulk_enroll_preview),
                name='batches_bulk_enroll_preview',
            ),
            path(
                'bulk-enroll/<uuid:job_id>/confirm/',
                make_view(admin_bulk_views.bulk_enroll_confirm),
                name='batches_bulk_enroll_confirm',
            ),
            path(
                'bulk-enroll/<uuid:job_id>/result/',
                make_view(admin_bulk_views.bulk_enroll_result),
                name='batches_bulk_enroll_result',
            ),
            path(
                'bulk-enroll/<uuid:job_id>/errors.csv',
                make_view(admin_bulk_views.bulk_enroll_error_report),
                name='batches_bulk_enroll_error_report',
            ),
        ]
        return custom_urls + super().get_urls()

    def _wrap_view(self, view):
        """
        Wrap a view with the admin site's standard permission / CSRF
        machinery, exactly as Django's own ModelAdmin does internally.
        """
        def wrapper(*args, **kwargs):
            return self.admin_site.admin_view(view)(*args, **kwargs)
        wrapper.model_admin = self
        return wrapper
