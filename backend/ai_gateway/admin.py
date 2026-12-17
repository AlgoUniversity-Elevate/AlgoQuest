# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib import admin
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.urls import path, reverse

from .dashboard import build_cost_dashboard_data
from .models import AiLessonCache, AiRateLimitConfig, AiUsageLog


@admin.register(AiRateLimitConfig)
class AiRateLimitConfigAdmin(admin.ModelAdmin):
    list_display = (
        "daily_user_quota",
        "lesson_cooldown_seconds",
        "daily_user_cost_cap_usd",
        "global_daily_cost_cap_usd",
        "cache_ttl_hours",
        "enforce_limits",
        "updated_at",
    )

    def has_add_permission(self, request):
        return not AiRateLimitConfig.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        config = AiRateLimitConfig.get_solo()
        return HttpResponseRedirect(
            reverse("admin:ai_gateway_airatelimitconfig_change", args=[config.pk])
        )


@admin.register(AiLessonCache)
class AiLessonCacheAdmin(admin.ModelAdmin):
    list_display = (
        "lesson",
        "feature",
        "prompt_version",
        "provider",
        "model",
        "hit_count",
        "updated_at",
    )
    list_filter = ("feature", "provider", "prompt_version")
    search_fields = ("lesson__title", "content_hash", "model")
    readonly_fields = (
        "lesson",
        "feature",
        "content_hash",
        "prompt_version",
        "provider",
        "model",
        "hit_count",
        "created_at",
        "updated_at",
    )
    actions = ["invalidate_selected_caches"]

    @admin.action(description="Invalidate selected cached AI results")
    def invalidate_selected_caches(self, request, queryset):
        deleted, _ = queryset.delete()
        self.message_user(request, f"Invalidated {deleted} cached AI result(s).")


@admin.register(AiUsageLog)
class AiUsageLogAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "user",
        "lesson",
        "feature",
        "status",
        "cache_hit",
        "provider",
        "key_fingerprint",
        "total_tokens",
        "estimated_cost_usd",
    )
    list_filter = ("feature", "status", "cache_hit", "provider", "created_at")
    search_fields = ("user__email", "lesson__title", "key_fingerprint", "model", "error_detail")
    readonly_fields = (
        "user",
        "lesson",
        "feature",
        "status",
        "cache_hit",
        "provider",
        "model",
        "key_fingerprint",
        "prompt_tokens",
        "completion_tokens",
        "total_tokens",
        "estimated_cost_usd",
        "latency_ms",
        "error_detail",
        "created_at",
    )
    date_hierarchy = "created_at"
    change_list_template = "admin/ai_gateway/aiusagelog/change_list.html"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def get_urls(self):
        custom = [
            path(
                "cost-dashboard/",
                self.admin_site.admin_view(self.cost_dashboard_view),
                name="ai_gateway_cost_dashboard",
            ),
        ]
        return custom + super().get_urls()

    def cost_dashboard_view(self, request):
        data = build_cost_dashboard_data()
        ctx = {
            **self.admin_site.each_context(request),
            "opts": self.model._meta,
            "title": "AI Key Pool & Cost Dashboard",
            "dashboard": data,
            "config_url": reverse(
                "admin:ai_gateway_airatelimitconfig_change",
                args=[data["config"]["id"]],
            ),
            "changelist_url": reverse("admin:ai_gateway_aiusagelog_changelist"),
            "cache_list_url": reverse("admin:ai_gateway_ailessoncache_changelist"),
        }
        return render(request, "admin/ai_gateway/cost_dashboard.html", ctx)
