# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from rest_framework import serializers

from .models import ReferralAttribution, ReferralCode, RewardLedgerEntry


class ReferralCodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReferralCode
        fields = ['code', 'created_at']


class ReferralAttributionSerializer(serializers.ModelSerializer):
    referred_email = serializers.EmailField(source='referred_user.email', read_only=True)

    class Meta:
        model = ReferralAttribution
        fields = ['id', 'referred_email', 'code_used', 'status', 'created_at', 'converted_at']


class RewardLedgerEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = RewardLedgerEntry
        fields = ['id', 'enrollment', 'amount', 'currency', 'status', 'created_at']
