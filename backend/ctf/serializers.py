# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from rest_framework import serializers

from .models import CTFEvent, Challenge


def display_name(user):
    """Public display name – never expose email addresses."""
    return (user.first_name or 'player').strip()


class EventSerializer(serializers.ModelSerializer):
    phase = serializers.SerializerMethodField()
    frozen = serializers.SerializerMethodField()
    challenge_count = serializers.IntegerField(read_only=True, default=0)
    participant_count = serializers.IntegerField(read_only=True, default=0)
    cohort_slug = serializers.SerializerMethodField()

    class Meta:
        model = CTFEvent
        fields = [
            'slug', 'title', 'tagline', 'kind', 'team_mode', 'max_team_size', 'banner_url',
            'starts_at', 'ends_at', 'freeze_at', 'phase', 'frozen', 'registration_open',
            'require_enrollment', 'cohort_slug', 'challenge_count', 'participant_count',
        ]

    def get_cohort_slug(self, obj):
        return obj.cohort_slug or None

    def get_phase(self, obj):
        return obj.phase()

    def get_frozen(self, obj):
        return obj.is_frozen()


class EventDetailSerializer(EventSerializer):
    class Meta(EventSerializer.Meta):
        fields = EventSerializer.Meta.fields + ['description', 'rules', 'prizes']


class ChallengeListSerializer(serializers.ModelSerializer):
    """Lightweight card. Values come from precomputed context, never the flag."""
    points = serializers.SerializerMethodField()
    solves = serializers.SerializerMethodField()
    solved = serializers.SerializerMethodField()
    hint_count = serializers.IntegerField(read_only=True, default=0)
    file_count = serializers.IntegerField(read_only=True, default=0)
    tags = serializers.ListField(source='tag_list', read_only=True)

    class Meta:
        model = Challenge
        fields = ['id', 'title', 'category', 'difficulty', 'tier', 'points', 'solves', 'solved', 'tags', 'hint_count', 'file_count', 'connection_info']

    def get_points(self, obj):
        return self.context['stats'].get(obj.id, (obj.points, 0))[0]

    def get_solves(self, obj):
        return self.context['stats'].get(obj.id, (obj.points, 0))[1]

    def get_solved(self, obj):
        return obj.id in self.context['solved_ids']
