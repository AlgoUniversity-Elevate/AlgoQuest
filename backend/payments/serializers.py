# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from rest_framework import serializers


class CreateOrderSerializer(serializers.Serializer):
    """Input for creating a checkout order. Client-supplied amounts are ignored."""

    cohortId = serializers.CharField(required=False)
    cohortSlug = serializers.CharField(required=False)
    planId = serializers.CharField()

    def validate(self, attrs):
        if not attrs.get('cohortId') and not attrs.get('cohortSlug'):
            raise serializers.ValidationError(
                {'cohortId': 'cohortId or cohortSlug is required'}
            )
        return attrs


class VerifyPaymentSerializer(serializers.Serializer):
    """Input for verifying a checkout payment."""

    razorpay_order_id = serializers.CharField()
    razorpay_payment_id = serializers.CharField()
    razorpay_signature = serializers.CharField()
