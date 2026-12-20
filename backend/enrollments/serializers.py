# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from rest_framework import serializers
from .models import Enrollment, Refund


class EnrollmentSerializer(serializers.ModelSerializer):
    """Enrollment serializer with camelCase output."""

    class Meta:
        model = Enrollment
        fields = '__all__'

    def to_representation(self, instance):
        return {
            'id': str(instance.id),
            'userId': str(instance.user_id),
            'cohortId': str(instance.cohort_id),
            'cohortSlug': instance.cohort.slug,
            'paymentId': instance.payment_id,
            'orderId': instance.order_id,
            'amount': float(instance.amount),
            'status': instance.status,
            'enrolledAt': instance.enrolled_at.isoformat(),
            'expiresAt': instance.expires_at.isoformat() if instance.expires_at else None,
        }


class CreateEnrollmentSerializer(serializers.Serializer):
    """Serializer for creating enrollments."""
    cohortId = serializers.CharField()
    cohortSlug = serializers.CharField()


class RefundSerializer(serializers.ModelSerializer):
    """Refund serializer with camelCase output."""

    class Meta:
        model = Refund
        fields = '__all__'

    def to_representation(self, instance):
        return {
            'id': str(instance.id),
            'enrollmentId': str(instance.enrollment_id),
            'cohortSlug': instance.enrollment.cohort.slug,
            'cohortName': instance.enrollment.cohort.name,
            'userEmail': instance.user.email,
            'reason': instance.reason,
            'amount': float(instance.amount),
            'progressPercent': instance.progress_percent,
            'status': instance.status,
            'requestedAt': instance.requested_at.isoformat(),
            'reviewedBy': instance.reviewed_by.email if instance.reviewed_by else None,
            'reviewedAt': instance.reviewed_at.isoformat() if instance.reviewed_at else None,
            'adminNote': instance.admin_note,
            'razorpayRefundId': instance.razorpay_refund_id,
            'failureReason': instance.failure_reason,
        }
