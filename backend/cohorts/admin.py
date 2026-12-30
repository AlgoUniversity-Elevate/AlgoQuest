# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import csv
import io

from django.contrib import admin, messages
from django.contrib.admin.helpers import ACTION_CHECKBOX_NAME
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from import_export import resources
from import_export.admin import ImportExportModelAdmin

from users.admin_mixins import CohortScopedAdminMixin, PlatformAdminOnlyMixin
from users.rbac import can_edit_pricing

from .models import Cohort, PricingPlan


def import_students_from_csv(modeladmin, request, queryset):
    """Admin action: bulk-enroll students into a cohort via CSV upload."""
    if queryset.count() != 1:
        modeladmin.message_user(
            request,
            "Please select exactly one cohort to import students into.",
            level=messages.ERROR,
        )
        return

    cohort = queryset.first()

    if 'apply' in request.POST:
        csv_file = request.FILES.get('csv_file')
        if not csv_file:
            modeladmin.message_user(request, "No file uploaded.", level=messages.ERROR)
            return render(request, 'admin/enrollments/import_csv.html', {
                'cohort': cohort,
                'queryset': queryset,
                'action_checkbox_name': ACTION_CHECKBOX_NAME,
                'opts': modeladmin.model._meta,
                'title': f'Import students into {cohort.name}',
                **modeladmin.admin_site.each_context(request),
            })

        from django.contrib.auth import get_user_model
        from enrollments.models import Enrollment
        User = get_user_model()

        enrolled = 0
        skipped_not_found = 0
        skipped_already_enrolled = 0

        try:
            decoded = csv_file.read().decode('utf-8-sig')
            reader = csv.DictReader(io.StringIO(decoded))
            for row in reader:
                email = row.get('email', '').strip()
                if not email:
                    continue

                try:
                    user = User.objects.get(email=email)
                except User.DoesNotExist:
                    skipped_not_found += 1
                    continue

                if Enrollment.objects.filter(user=user, cohort=cohort).exists():
                    skipped_already_enrolled += 1
                    continue

                Enrollment.objects.create(
                    user=user,
                    cohort=cohort,
                    amount=0,
                    status='active',
                )
                enrolled += 1
        except Exception as exc:
            modeladmin.message_user(request, f"Error reading CSV: {exc}", level=messages.ERROR)
            return render(request, 'admin/enrollments/import_csv.html', {
                'cohort': cohort,
                'queryset': queryset,
                'action_checkbox_name': ACTION_CHECKBOX_NAME,
                'opts': modeladmin.model._meta,
                'title': f'Import students into {cohort.name}',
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

    return render(request, 'admin/enrollments/import_csv.html', {
        'cohort': cohort,
        'queryset': queryset,
        'action_checkbox_name': ACTION_CHECKBOX_NAME,
        'opts': modeladmin.model._meta,
        'title': f'Import students into {cohort.name}',
        **modeladmin.admin_site.each_context(request),
    })


import_students_from_csv.short_description = "Import students from CSV"


# Resource classes for import/export
class CohortResource(resources.ModelResource):
    class Meta:
        model = Cohort
        fields = ('id', 'name', 'slug', 'description', 'long_description', 'icon', 'color',
                  'image', 'hero_video_url', 'duration', 'level', 'enrolled_count', 'start_date',
                  'price', 'original_price', 'is_active', 'created_at', 'updated_at')
        export_order = fields


class PricingPlanResource(resources.ModelResource):
    class Meta:
        model = PricingPlan
        fields = ('id', 'cohort', 'plan_id', 'name', 'badge', 'original_price', 'price',
                  'price_per_month', 'gst_rate', 'total', 'description', 'highlight', 'display_order')
        export_order = fields


class PricingPlanInline(admin.TabularInline):
    model = PricingPlan
    extra = 0
    fields = ['plan_id', 'name', 'badge', 'original_price', 'price', 'price_per_month', 'gst_rate', 'total', 'description', 'highlight', 'display_order']
    ordering = ['display_order']

    def has_add_permission(self, request, obj=None):
        return can_edit_pricing(request.user)

    def has_change_permission(self, request, obj=None):
        return can_edit_pricing(request.user)

    def has_delete_permission(self, request, obj=None):
        return can_edit_pricing(request.user)


@admin.register(Cohort)
class CohortAdmin(CohortScopedAdminMixin, ImportExportModelAdmin):
    cohort_lookup = 'id'
    resource_class = CohortResource
    list_display = ['name', 'slug', 'level', 'duration', 'price', 'enrolled_count', 'is_active']
    list_filter = ['level', 'is_active']
    actions = [import_students_from_csv]
    search_fields = ['name', 'slug', 'description']
    prepopulated_fields = {'slug': ('name',)}
    ordering = ['-created_at']
    inlines = [PricingPlanInline]

    # Use filter_horizontal for nice multi-select UI
    filter_horizontal = ['mentors', 'testimonials', 'faqs', 'pain_points', 'transformations', 'achievements', 'why_different_cards', 'mentor_insights']

    fieldsets = (
        ('Basic Info', {
            'fields': ('name', 'slug', 'description', 'long_description')
        }),
        ('Display', {
            'fields': ('icon', 'color', 'image', 'hero_video_url', 'level', 'duration', 'start_date'),
            'description': 'Hero background: if video URL is provided, it plays instead of the image.'
        }),
        ('Pricing & Stats', {
            'fields': ('price', 'original_price', 'enrolled_count', 'is_active')
        }),
        ('Curriculum', {
            'fields': ('features', 'curriculum'),
            'classes': ('collapse',),
        }),
        ('Per-Cohort Content', {
            'fields': ('mentors', 'testimonials', 'faqs', 'pain_points', 'transformations'),
            'description': 'Select content for this cohort. Leave empty to use defaults on frontend.'
        }),
        ('Achievements / Success Stories', {
            'fields': ('achievements',),
            'description': 'Optional: Select achievements to showcase on this cohort page.'
        }),
        ('Why Elevate is Different', {
            'fields': (
                'why_different_cards',
                'why_different_video_url', 'why_different_video_thumbnail',
                'why_different_presenter_name', 'why_different_presenter_title'
            ),
            'description': 'Optional: Configure the "Why Elevate is Different" section. Leave cards empty to hide the section.'
        }),
        ('Program Overview Video', {
            'fields': (
                'program_overview_video_url',
                'program_overview_video_title',
                'program_overview_video_subtitle'
            ),
            'description': 'Optional: Add a curriculum walkthrough video for the "Everything You Need" section.'
        }),
        ('Mentor Insights', {
            'fields': (
                'mentor_insights',
                'mentor_insights_headline',
                'mentor_insights_subtitle'
            ),
            'description': 'Optional: Select mentor insight videos for the "Top 1% Engineers Mindset" section.'
        }),
    )

    def has_add_permission(self, request):
        return can_edit_pricing(request.user)

    def has_change_permission(self, request, obj=None):
        return can_edit_pricing(request.user)

    def has_delete_permission(self, request, obj=None):
        return can_edit_pricing(request.user)


@admin.register(PricingPlan)
class PricingPlanAdmin(PlatformAdminOnlyMixin, ImportExportModelAdmin):
    resource_class = PricingPlanResource
    list_display = ['cohort', 'name', 'plan_id', 'price', 'total', 'highlight', 'display_order']
    list_filter = ['cohort', 'highlight']
    search_fields = ['cohort__name', 'name', 'plan_id']
    ordering = ['cohort', 'display_order']
