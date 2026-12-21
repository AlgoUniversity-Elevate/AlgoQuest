
import uuid

from django.conf import settings
from django.db import models


class Announcement(models.Model):
    PROGRESS_ALL = 'all'
    PROGRESS_NOT_STARTED = 'not_started'
    PROGRESS_IN_PROGRESS = 'in_progress'
    PROGRESS_COMPLETED = 'completed'

    PROGRESS_CHOICES = [
        (PROGRESS_ALL, 'All students'),
        (PROGRESS_NOT_STARTED, 'Not started'),
        (PROGRESS_IN_PROGRESS, 'In progress'),
        (PROGRESS_COMPLETED, 'Completed'),
    ]

    STATUS_DRAFT = 'draft'
    STATUS_SCHEDULED = 'scheduled'
    STATUS_SENT = 'sent'

    STATUS_CHOICES = [
        (STATUS_DRAFT, 'Draft'),
        (STATUS_SCHEDULED, 'Scheduled'),
        (STATUS_SENT, 'Sent'),
    ]

    title = models.CharField(max_length=200)
    message = models.TextField()
    target_url = models.URLField(blank=True)

    batch = models.ForeignKey(
        'batches.Batch',
        on_delete=models.CASCADE,
        related_name='announcements',
    )

    progress_segment = models.CharField(
        max_length=20,
        choices=PROGRESS_CHOICES,
        default=PROGRESS_ALL,
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_DRAFT,
    )

    scheduled_at = models.DateTimeField(null=True, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_announcements',
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class AnnouncementRecipient(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_SENT = 'sent'
    STATUS_FAILED = 'failed'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_SENT, 'Sent'),
        (STATUS_FAILED, 'Failed'),
    ]

    announcement = models.ForeignKey(
        Announcement,
        on_delete=models.CASCADE,
        related_name='recipients',
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='announcement_recipients',
    )

    email = models.EmailField()
    tracking_token = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
    )

    delivery_status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
    )

    delivered_at = models.DateTimeField(null=True, blank=True)
    opened_at = models.DateTimeField(null=True, blank=True)
    clicked_at = models.DateTimeField(null=True, blank=True)
    click_count = models.PositiveIntegerField(default=0)
    error_message = models.TextField(blank=True)

    class Meta:
        ordering = ['-delivered_at']
        unique_together = ('announcement', 'user')

    def __str__(self):
        return f'{self.email} — {self.announcement.title}'
