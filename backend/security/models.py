# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.conf import settings
from django.db import models
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType


class SecurityEvent(models.Model):
    EVENT_TYPES = [
        ('screen_share_attempt', 'Screen Share Attempt'),
        ('screen_share_active', 'Screen Share Active'),
        ('screen_share_ended', 'Screen Share Ended'),
        ('tab_hidden', 'Tab Hidden'),
        ('window_blur', 'Window Blur'),
        ('printscreen_attempt', 'PrintScreen Attempt'),
        ('right_click_blocked', 'Right Click Blocked'),
        ('devtools_detected', 'DevTools Detected'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='security_events',
    )
    event_type = models.CharField(max_length=50, choices=EVENT_TYPES)
    lesson_id = models.IntegerField(null=True, blank=True)
    cohort_slug = models.CharField(max_length=100, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = 'security_events'
        ordering = ['-timestamp']
        verbose_name = 'Security Event'
        verbose_name_plural = 'Security Events'

    def __str__(self):
        return f"{self.user.email} — {self.event_type} at {self.timestamp:%Y-%m-%d %H:%M:%S}"
class AdminAuditLog(models.Model):
    """Records changes made to important application records by admins."""

    ACTION_CHOICES = [
        ('CREATE', 'Created'),
        ('UPDATE', 'Updated'),
        ('DELETE', 'Deleted'),
    ]

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='admin_audit_logs',
    )

    action = models.CharField(max_length=10, choices=ACTION_CHOICES)

    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.PROTECT,
    )

    object_id = models.CharField(max_length=64)
    content_object = GenericForeignKey('content_type', 'object_id')
    object_repr = models.CharField(max_length=255)
    changes = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'admin_audit_logs'
        ordering = ['-created_at']
        verbose_name = 'Admin Audit Log'
        verbose_name_plural = 'Admin Audit Logs'

    def __str__(self):
        actor_name = self.actor.email if self.actor else 'Unknown'
        return f'{actor_name} — {self.action} — {self.object_repr}'
