# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models

handle_validator = RegexValidator(
    r"^[a-z0-9][a-z0-9_-]{2,29}$",
    "Handle must be 3-30 characters: lowercase letters, numbers, _ or -.",
)


class PublicProfile(models.Model):
    """A learner's opt-in public portfolio. Everything is private by default."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="public_profile",
    )
    handle = models.CharField(max_length=30, unique=True, validators=[handle_validator])
    headline = models.CharField(max_length=140, blank=True)

    is_public = models.BooleanField(default=False)
    show_badges = models.BooleanField(default=False)
    show_streak = models.BooleanField(default=False)
    show_projects = models.BooleanField(default=False)
    show_certificates = models.BooleanField(default=False)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.handle
