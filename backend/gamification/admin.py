# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib import admin

from .models import (
    LeaderboardSeason,
    QuestContribution,
    QuestDefinition,
    SeasonStanding,
    StreakFreezeLog,
    UserGamification,
    UserQuest,
    XPEvent,
)


@admin.register(UserGamification)
class UserGamificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'level', 'total_xp', 'freeze_tokens', 'updated_at']
    search_fields = ['user__email', 'user__first_name']
    ordering = ['-total_xp']


@admin.register(XPEvent)
class XPEventAdmin(admin.ModelAdmin):
    list_display = ['user', 'source_type', 'amount', 'cohort', 'idempotency_key', 'created_at']
    list_filter = ['source_type', 'cohort']
    search_fields = ['user__email', 'idempotency_key']
    readonly_fields = ['user', 'cohort', 'source_type', 'amount', 'idempotency_key', 'metadata', 'created_at']
    ordering = ['-created_at']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(StreakFreezeLog)
class StreakFreezeLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'covered_date', 'source', 'created_at']
    list_filter = ['source', 'covered_date']
    search_fields = ['user__email']
    readonly_fields = ['user', 'covered_date', 'source', 'created_at']


@admin.register(QuestDefinition)
class QuestDefinitionAdmin(admin.ModelAdmin):
    list_display = ['slug', 'title', 'period', 'metric', 'target_value', 'xp_reward', 'freeze_token_reward', 'is_active']
    list_filter = ['period', 'metric', 'is_active']
    search_fields = ['slug', 'title']


@admin.register(UserQuest)
class UserQuestAdmin(admin.ModelAdmin):
    list_display = ['user', 'quest', 'period_start', 'period_end', 'progress_value', 'completed_at', 'claimed_at']
    list_filter = ['quest__period', 'period_start']
    search_fields = ['user__email', 'quest__slug']


@admin.register(QuestContribution)
class QuestContributionAdmin(admin.ModelAdmin):
    list_display = ['user_quest', 'contribution_key', 'created_at']
    search_fields = ['user_quest__user__email', 'contribution_key']


@admin.register(LeaderboardSeason)
class LeaderboardSeasonAdmin(admin.ModelAdmin):
    list_display = ['slug', 'name', 'starts_at', 'ends_at', 'is_active']
    list_filter = ['is_active']
    search_fields = ['slug', 'name']


@admin.register(SeasonStanding)
class SeasonStandingAdmin(admin.ModelAdmin):
    list_display = ['season', 'cohort', 'user', 'xp', 'updated_at']
    list_filter = ['season', 'cohort']
    search_fields = ['user__email', 'season__slug']
