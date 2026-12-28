# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.db import models
from django.conf import settings


class Enrollment(models.Model):
    """Enrollment model linking users to cohorts."""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('refunded', 'Refunded'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='enrollments'
    )
    cohort = models.ForeignKey(
        'cohorts.Cohort',
        on_delete=models.CASCADE,
        related_name='enrollments'
    )
    payment_id = models.CharField(max_length=100, blank=True)
    order_id = models.CharField(max_length=100, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    enrolled_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'enrollments'
        unique_together = ['user', 'cohort']  # Prevent duplicate enrollment
        ordering = ['-enrolled_at']

    def __str__(self):
        return f"{self.user.email} - {self.cohort.name}"


class Refund(models.Model):
    """A student's refund request and, once approved, the completed refund."""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    enrollment = models.ForeignKey(
        Enrollment, on_delete=models.CASCADE, related_name='refunds'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='refund_requests'
    )
    reason = models.TextField(blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    progress_percent = models.FloatField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    requested_at = models.DateTimeField(auto_now_add=True)

    # Audit trail: who decided, when, and why
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='reviewed_refunds'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    admin_note = models.TextField(blank=True)

    # Razorpay result
    razorpay_refund_id = models.CharField(max_length=100, blank=True)
    failure_reason = models.TextField(blank=True)

    class Meta:
        db_table = 'refunds'
        ordering = ['-requested_at']
        constraints = [
            # At most one open request per enrollment
            models.UniqueConstraint(
                fields=['enrollment'], condition=models.Q(status='pending'),
                name='one_pending_refund_per_enrollment',
            ),
        ]

    def __str__(self):
        return f"Refund #{self.pk} ({self.status}) - {self.enrollment}"
