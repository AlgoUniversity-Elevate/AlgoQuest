# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from rest_framework import serializers

from .models import PublicProfile


class PublicProfileSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = PublicProfile
        fields = [
            "handle",
            "headline",
            "is_public",
            "show_badges",
            "show_streak",
            "show_projects",
            "show_certificates",
        ]
