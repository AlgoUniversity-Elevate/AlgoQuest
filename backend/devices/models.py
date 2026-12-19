# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import hashlib
import hmac
import secrets

from django.conf import settings
from django.db import models
from django.utils import timezone

DEVICE_STATUS_CHOICES = [
    ('active', 'Active'),
    ('deactivated', 'Deactivated'),
]

TRANSFER_STATUS_CHOICES = [
    ('pending', 'Pending'),
    ('approved', 'Approved'),
    ('rejected', 'Rejected'),
]

AUDIT_EVENT_TYPES = [
    ('login_success', 'Login Success'),
    ('login_failure', 'Login Failure'),
    ('device_registered', 'Device Registered (first-time)'),
    ('device_mismatch', 'Device Mismatch (blocked)'),
    ('device_reactivated', 'Device Reactivated (via approved transfer)'),
    ('fingerprint_drift', 'Fingerprint Drift (soft signal, not blocking)'),
    ('transfer_submitted', 'Transfer Request Submitted'),
    ('transfer_approved', 'Transfer Request Approved'),
    ('transfer_rejected', 'Transfer Request Rejected'),
    ('refresh_token_reused', 'Refresh Token Reuse Detected (possible theft)'),
    ('refresh_success', 'Refresh Token Rotated Successfully'),
    ('session_revoked', 'Session Revoked by User'),
    ('sessions_revoked', 'All Sessions Revoked by User'),
]


def generate_opaque_token():
    """64 bytes of CSPRNG entropy, urlsafe-encoded. Sent to the client raw, only the hash is stored."""
    return secrets.token_urlsafe(64)


def hash_token(raw_token):
    """HMAC-SHA256 of an opaque refresh token, keyed by SECRET_KEY.

    Mirrors users.models.hash_otp_code — duplicated rather than imported so this
    app stays self-contained, matching how the `security` app has no cross-app
    imports from `users` either.
    """
    return hmac.new(settings.SECRET_KEY.encode(), raw_token.encode(), hashlib.sha256).hexdigest()


class Device(models.Model):
    """A browser/device bound to a user account. At most one row per user has status='active'
    at a time — enforced at the application layer (get_active_device), not a DB constraint,
    since deactivated devices must remain as history after a transfer."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='devices')
    device_uuid = models.UUIDField(db_index=True)
    fingerprint_hash = models.CharField(max_length=64, blank=True)
    status = models.CharField(max_length=12, choices=DEVICE_STATUS_CHOICES, default='active')
    user_agent = models.TextField(blank=True)
    platform = models.CharField(max_length=100, blank=True)
    first_seen_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'devices'
        indexes = [models.Index(fields=['user', 'status'])]
        ordering = ['-last_seen_at']

    def __str__(self):
        return f"{self.user.email} — {self.device_uuid} ({self.status})"

    @classmethod
    def get_active_device(cls, user):
        return cls.objects.filter(user=user, status='active').order_by('-last_seen_at').first()


class RefreshToken(models.Model):
    """Opaque, DB-backed refresh token (not SimpleJWT's). device is nullable so
    staff/superuser accounts — exempt from device binding — can still get a refresh
    token without a sentinel Device row."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='refresh_tokens')
    device = models.ForeignKey(
        Device, null=True, blank=True, on_delete=models.SET_NULL, related_name='refresh_tokens'
    )
    token_hash = models.CharField(max_length=64, db_index=True, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)
    replaced_by = models.ForeignKey(
        'self', null=True, blank=True, on_delete=models.SET_NULL, related_name='replaces'
    )

    class Meta:
        db_table = 'device_refresh_tokens'

    def is_valid(self):
        return self.revoked_at is None and timezone.now() < self.expires_at

    def __str__(self):
        return f"RefreshToken(user={self.user_id}, device={self.device_id}, revoked={bool(self.revoked_at)})"


class DeviceTransferRequest(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='transfer_requests')
    old_device = models.ForeignKey(
        Device, null=True, blank=True, on_delete=models.SET_NULL, related_name='superseded_by_requests'
    )
    requested_device_uuid = models.UUIDField()
    requested_fingerprint_hash = models.CharField(max_length=64, blank=True)
    requested_user_agent = models.TextField(blank=True)
    reason = models.TextField()
    status = models.CharField(max_length=10, choices=TRANSFER_STATUS_CHOICES, default='pending')
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='reviewed_transfer_requests',
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'device_transfer_requests'
        ordering = ['-created_at']

    def __str__(self):
        return f"TransferRequest({self.user.email}, {self.status})"


class DeviceAuditLog(models.Model):
    """Mirrors security.SecurityEvent's shape for a different domain (device/auth events
    rather than proctoring events)."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='device_audit_logs'
    )
    event_type = models.CharField(max_length=30, choices=AUDIT_EVENT_TYPES)
    device = models.ForeignKey(
        Device, null=True, blank=True, on_delete=models.SET_NULL, related_name='audit_logs'
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'device_audit_logs'
        ordering = ['-created_at']
        verbose_name = 'Device Audit Log'
        verbose_name_plural = 'Device Audit Logs'

    def __str__(self):
        who = self.user.email if self.user else 'unknown'
        return f"{who} — {self.event_type} at {self.created_at:%Y-%m-%d %H:%M:%S}"
