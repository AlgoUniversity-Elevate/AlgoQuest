# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import uuid

from django.db import models
from django.conf import settings


class Batch(models.Model):
    cohort = models.ForeignKey('cohorts.Cohort', on_delete=models.CASCADE, related_name='batches')
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['start_date']
        unique_together = ('cohort', 'name')

    def __str__(self):
        return f"{self.cohort.name} — {self.name}"


class BatchEnrollment(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='batch_enrollments'
    )
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name='enrollments')
    enrolled_at = models.DateTimeField(auto_now_add=True)
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='batch_assignments'
    )
    notes = models.TextField(blank=True)

    class Meta:
        unique_together = ('user', 'batch')
        ordering = ['-enrolled_at']

    def __str__(self):
        return f"{self.user.email} in {self.batch}"


# ---------------------------------------------------------------------------
# Bulk enrollment staging models
# ---------------------------------------------------------------------------

class BulkEnrollmentJob(models.Model):
    """
    Temporary staging record created when an admin uploads a CSV for bulk
    enrollment.  Holds aggregate counts after import; the individual parsed
    rows are stored in BulkEnrollmentRow.

    The job is intentionally lightweight so that only a UUID needs to travel
    through the URL between the upload, preview, confirm, and result pages —
    no session storage required.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='bulk_enrollment_jobs',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    STATUS_PENDING = 'pending'
    STATUS_QUEUED = 'queued'
    STATUS_PROCESSING = 'processing'
    STATUS_COMPLETED = 'completed'
    STATUS_FAILED = 'failed'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_QUEUED, 'Queued'),
        (STATUS_PROCESSING, 'Processing'),
        (STATUS_COMPLETED, 'Completed'),
        (STATUS_FAILED, 'Failed'),
    ]

    # Populated after import_service runs
    enrolled_count = models.IntegerField(default=0)
    skipped_count = models.IntegerField(default=0)
    failed_count = models.IntegerField(default=0)
    is_imported = models.BooleanField(default=False)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
    )
    task_id = models.CharField(max_length=255, blank=True, default='')
    error_message = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Bulk Enrollment Job'
        verbose_name_plural = 'Bulk Enrollment Jobs'

    def __str__(self):
        return f"BulkEnrollmentJob {self.id} by {self.created_by_id}"

    @property
    def total_rows(self):
        return self.rows.count()

    @property
    def valid_count(self):
        return self.rows.filter(status='valid').count()


class BulkEnrollmentRow(models.Model):
    """
    One validated CSV row belonging to a BulkEnrollmentJob.

    Storing rows in the database (rather than the session or a flat file)
    allows large uploads (5 000+ rows) to be handled safely and makes the
    error-report download a simple query rather than a deserialization step.
    """

    STATUS_VALID = 'valid'
    STATUS_ERROR = 'error'
    STATUS_SKIPPED = 'skipped'
    STATUS_CHOICES = [
        (STATUS_VALID, 'Valid'),
        (STATUS_ERROR, 'Error'),
        (STATUS_SKIPPED, 'Skipped'),
    ]

    job = models.ForeignKey(
        BulkEnrollmentJob,
        on_delete=models.CASCADE,
        related_name='rows',
    )
    row_number = models.IntegerField()
    user_email = models.CharField(max_length=254)
    batch_name = models.CharField(max_length=200)
    assigned_by_email = models.CharField(max_length=254)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    message = models.CharField(max_length=500)

    class Meta:
        ordering = ['row_number']
        verbose_name = 'Bulk Enrollment Row'
        verbose_name_plural = 'Bulk Enrollment Rows'

    def __str__(self):
        return f"Row {self.row_number} — {self.user_email} ({self.status})"
