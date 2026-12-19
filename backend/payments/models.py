# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from decimal import Decimal
from django.db import models


class WebhookEvent(models.Model):
    """Stores every received Razorpay webhook event for audit, deduplication, and retry tracking."""

    STATUS_PENDING = 'pending'
    STATUS_PROCESSED = 'processed'
    STATUS_FAILED = 'failed'
    STATUS_IGNORED = 'ignored'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_PROCESSED, 'Processed'),
        (STATUS_FAILED, 'Failed'),
        (STATUS_IGNORED, 'Ignored'),
    ]

    event_id = models.CharField(max_length=255, unique=True)
    event_type = models.CharField(max_length=100, db_index=True)
    payload = models.JSONField(default=dict)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
        db_index=True,
    )
    attempts = models.PositiveIntegerField(default=0)
    last_error = models.TextField(blank=True)
    alert_sent = models.BooleanField(default=False)
    alert_in_progress = models.BooleanField(default=False)
    received_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'payment_webhook_events'
        ordering = ['-received_at']

    def __str__(self):
        return f"{self.event_type} ({self.event_id}) [{self.status}]"


class ProcessedRefund(models.Model):
    """Tracks applied Razorpay refund IDs so partial refunds are never double-counted across events."""

    refund_id = models.CharField(max_length=100, unique=True)
    enrollment = models.ForeignKey(
        'enrollments.Enrollment',
        on_delete=models.CASCADE,
        related_name='processed_refunds',
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    applied_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'payment_processed_refunds'
        ordering = ['-applied_at']

    def __str__(self):
        return f"{self.refund_id} ({self.amount})"
