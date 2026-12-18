# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from rest_framework import serializers

from .models import LeaderboardSeason, UserQuest, XPEvent


class XPEventSerializer(serializers.ModelSerializer):
    sourceType = serializers.CharField(source='source_type')
    sourceLabel = serializers.SerializerMethodField()
    cohortSlug = serializers.SerializerMethodField()
    cohortName = serializers.SerializerMethodField()
    createdAt = serializers.DateTimeField(source='created_at')

    class Meta:
        model = XPEvent
        fields = [
            'id',
            'sourceType',
            'sourceLabel',
            'amount',
            'cohortSlug',
            'cohortName',
            'metadata',
            'createdAt',
        ]

    def get_sourceLabel(self, obj):
        return obj.get_source_type_display()

    def get_cohortSlug(self, obj):
        return obj.cohort.slug if obj.cohort_id else None

    def get_cohortName(self, obj):
        return obj.cohort.name if obj.cohort_id else None


class UserQuestSerializer(serializers.ModelSerializer):
    questId = serializers.IntegerField(source='quest.id')
    slug = serializers.SlugField(source='quest.slug')
    title = serializers.CharField(source='quest.title')
    description = serializers.CharField(source='quest.description')
    period = serializers.CharField(source='quest.period')
    metric = serializers.CharField(source='quest.metric')
    targetValue = serializers.IntegerField(source='quest.target_value')
    progressValue = serializers.IntegerField(source='progress_value')
    xpReward = serializers.IntegerField(source='quest.xp_reward')
    freezeTokenReward = serializers.IntegerField(source='quest.freeze_token_reward')
    periodStart = serializers.DateField(source='period_start')
    periodEnd = serializers.DateField(source='period_end')
    isCompleted = serializers.SerializerMethodField()
    isClaimed = serializers.SerializerMethodField()
    canClaim = serializers.SerializerMethodField()
    completedAt = serializers.DateTimeField(source='completed_at')
    claimedAt = serializers.DateTimeField(source='claimed_at')

    class Meta:
        model = UserQuest
        fields = [
            'id',
            'questId',
            'slug',
            'title',
            'description',
            'period',
            'metric',
            'targetValue',
            'progressValue',
            'xpReward',
            'freezeTokenReward',
            'periodStart',
            'periodEnd',
            'isCompleted',
            'isClaimed',
            'canClaim',
            'completedAt',
            'claimedAt',
        ]

    def get_isCompleted(self, obj):
        return obj.progress_value >= obj.quest.target_value

    def get_isClaimed(self, obj):
        return obj.claimed_at is not None

    def get_canClaim(self, obj):
        return obj.progress_value >= obj.quest.target_value and obj.claimed_at is None


class LeaderboardSeasonSerializer(serializers.ModelSerializer):
    startsAt = serializers.DateTimeField(source='starts_at')
    endsAt = serializers.DateTimeField(source='ends_at')
    isActive = serializers.BooleanField(source='is_active')

    class Meta:
        model = LeaderboardSeason
        fields = ['id', 'slug', 'name', 'startsAt', 'endsAt', 'isActive']
