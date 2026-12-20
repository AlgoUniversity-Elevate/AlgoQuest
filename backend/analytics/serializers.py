# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0

from rest_framework import serializers


class AnalyticsFilterSerializer(serializers.Serializer):
    cohort_id = serializers.IntegerField(
        required=False,
        min_value=1,
    )
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)

    def validate(self, attrs):
        start = attrs.get("start_date")
        end = attrs.get("end_date")

        if start and end and start > end:
            raise serializers.ValidationError({
                "end_date": "End date must be on or after start date."
            })

        return attrs
