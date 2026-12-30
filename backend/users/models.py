# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import hashlib
import hmac
import secrets
import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_DURATION_HOURS = 24


class User(AbstractUser):
    """Extended user model with additional fields."""
    phone = models.CharField(max_length=15, blank=True)
    avatar = models.URLField(blank=True)
    bio = models.TextField(blank=True)
    linkedin_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    location = models.CharField(max_length=100, blank=True)
    website_url = models.URLField(blank=True)

    class Meta:
        db_table = 'users'

    def __str__(self):
        return self.email or self.username


class PasswordResetToken(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reset_tokens'
    )
    token = models.UUIDField(default=uuid.uuid4, unique=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    used = models.BooleanField(default=False)

    def is_valid(self):
        return not self.used and self.created_at >= timezone.now() - timedelta(hours=1)

    class Meta:
        ordering = ['-created_at']


class LoginAttempt(models.Model):
    """Tracks failed login attempts per email for brute-force protection."""
    email = models.EmailField(unique=True, db_index=True)
    attempts = models.PositiveIntegerField(default=0)
    last_attempt_at = models.DateTimeField(null=True, blank=True)
    locked_until = models.DateTimeField(null=True, blank=True)

    def is_locked(self):
        return bool(self.locked_until and timezone.now() < self.locked_until)

    def record_failure(self):
        self.attempts += 1
        self.last_attempt_at = timezone.now()
        if self.attempts >= MAX_LOGIN_ATTEMPTS:
            self.locked_until = timezone.now() + timedelta(hours=LOCKOUT_DURATION_HOURS)
        self.save()

    def reset(self):
        self.attempts = 0
        self.locked_until = None
        self.last_attempt_at = None
        self.save()

    def __str__(self):
        return f"{self.email} ({self.attempts} attempts)"

    class Meta:
        verbose_name = "Login Attempt"
        verbose_name_plural = "Login Attempts"


def generate_otp_code():
    """Generate a random numeric OTP code, zero-padded to OTP_LENGTH digits."""
    length = settings.OTP_LENGTH
    code = secrets.randbelow(10 ** length)
    return str(code).zfill(length)


def hash_otp_code(code):
    """HMAC-SHA256 hash of an OTP code, keyed by SECRET_KEY. Never store the raw code."""
    return hmac.new(
        settings.SECRET_KEY.encode(), code.encode(), hashlib.sha256
    ).hexdigest()


class LoginOTP(models.Model):
    """One-time password issued for email-based login, as an alternative to password login."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='login_otps'
    )
    code_hash = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)
    attempts = models.PositiveSmallIntegerField(default=0)

    def is_valid(self):
        return (
            not self.used
            and timezone.now() <= self.expires_at
            and self.attempts < settings.OTP_MAX_ATTEMPTS
        )

    def matches(self, code):
        return hmac.compare_digest(self.code_hash, hash_otp_code(code))

    def __str__(self):
        return f"OTP for {self.user.email} (created {self.created_at})"

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Login OTP"
        verbose_name_plural = "Login OTPs"


PASSWORD_RESET_SESSION_MINUTES = 15


class PasswordResetOTP(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='password_reset_otps'
    )
    code_hash = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)
    attempts = models.PositiveSmallIntegerField(default=0)
    reset_session_token = models.UUIDField(null=True, blank=True, db_index=True)
    reset_session_expires_at = models.DateTimeField(null=True, blank=True)

    def is_valid(self):
        return (
            not self.used
            and timezone.now() <= self.expires_at
            and self.attempts < settings.OTP_MAX_ATTEMPTS
        )

    def matches(self, code):
        return hmac.compare_digest(self.code_hash, hash_otp_code(code))

    def is_reset_session_valid(self):
        return (
            self.used
            and self.reset_session_token is not None
            and self.reset_session_expires_at is not None
            and timezone.now() <= self.reset_session_expires_at
        )

    def __str__(self):
        return f"PasswordResetOTP for {self.user.email} (created {self.created_at})"

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Password Reset OTP"
        verbose_name_plural = "Password Reset OTPs"


class CohortRoleAssignment(models.Model):
    ROLE_TA = 'ta'
    ROLE_INSTRUCTOR = 'instructor'
    ROLE_CHOICES = (
        (ROLE_TA, 'Teaching Assistant'),
        (ROLE_INSTRUCTOR, 'Instructor'),
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='cohort_role_assignments',
    )
    cohort = models.ForeignKey(
        'cohorts.Cohort',
        on_delete=models.CASCADE,
        related_name='role_assignments',
    )
    batch = models.ForeignKey(
        'batches.Batch',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='role_assignments',
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='granted_role_assignments',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'cohort_role_assignments'
        ordering = ('-created_at',)
        constraints = (
            models.UniqueConstraint(
                fields=['user', 'cohort', 'role'],
                condition=models.Q(batch__isnull=True),
                name='unique_cohort_level_role_assignment',
            ),
            models.UniqueConstraint(
                fields=['user', 'cohort', 'batch', 'role'],
                condition=models.Q(batch__isnull=False),
                name='unique_batch_level_role_assignment',
            ),
        )

    def clean(self):
        super().clean()
        if self.batch_id and self.cohort_id and self.batch.cohort_id != self.cohort_id:
            raise ValidationError({'batch': 'Selected batch does not belong to the selected cohort.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        scope = f'{self.cohort.name} / {self.batch.name}' if self.batch_id else self.cohort.name
        return f'{self.user.email} ({self.get_role_display()} - {scope})'
