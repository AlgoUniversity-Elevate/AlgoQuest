# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from decimal import Decimal

from django.conf import settings
from django.db import models


class AiRateLimitConfig(models.Model):
    """Admin-configurable rate limits, cooldowns, cost caps, and cache TTL.

    Stored as a singleton row (pk=1) so changes made in Django Admin apply
    immediately across all Gunicorn worker processes.
    """

    daily_user_quota = models.PositiveIntegerField(
        default=20,
        help_text="Maximum live LLM generation calls allowed per user per day (in local timezone).",
    )
    lesson_cooldown_seconds = models.PositiveIntegerField(
        default=300,
        help_text="Minimum seconds a user must wait before regenerating AI content for the same lesson.",
    )
    daily_user_cost_cap_usd = models.DecimalField(
        max_digits=8,
        decimal_places=4,
        default=Decimal("0.5000"),
        help_text="Maximum estimated daily LLM spend (USD) per user. Set to 0 to disable per-user cost cap.",
    )
    global_daily_cost_cap_usd = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        default=Decimal("10.0000"),
        help_text="Maximum estimated daily LLM spend (USD) across all users. Set to 0 to disable global cap.",
    )
    cache_ttl_hours = models.PositiveIntegerField(
        default=168,
        help_text="Hours to serve cached lesson AI results before regenerating. Set to 0 to disable shared cache.",
    )
    enforce_limits = models.BooleanField(
        default=True,
        help_text="Master switch to enforce AI quotas, cooldowns, and cost caps.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "AI Rate Limit Config"
        verbose_name_plural = "AI Rate Limit Config"

    def __str__(self):
        return (
            f"AI Limits (quota={self.daily_user_quota}/day, "
            f"cooldown={self.lesson_cooldown_seconds}s, "
            f"user_cap=${self.daily_user_cost_cap_usd})"
        )

    @classmethod
    def get_solo(cls) -> "AiRateLimitConfig":
        """Return the active singleton config row, creating it from settings defaults if absent."""
        obj = cls.objects.order_by("pk").first()
        if obj is not None:
            return obj
        obj, _ = cls.objects.get_or_create(
            pk=1,
            defaults={
                "daily_user_quota": int(getattr(settings, "AI_DAILY_USER_QUOTA", 20)),
                "lesson_cooldown_seconds": int(getattr(settings, "AI_LESSON_COOLDOWN_SECONDS", 300)),
                "daily_user_cost_cap_usd": Decimal(str(getattr(settings, "AI_DAILY_USER_COST_CAP_USD", "0.5000"))),
                "global_daily_cost_cap_usd": Decimal(str(getattr(settings, "AI_GLOBAL_DAILY_COST_CAP_USD", "10.0000"))),
                "cache_ttl_hours": int(getattr(settings, "AI_CACHE_TTL_HOURS", 168)),
                "enforce_limits": bool(getattr(settings, "AI_ENFORCE_LIMITS", True)),
            },
        )
        return obj


class AiLessonCache(models.Model):
    """Shared per-lesson cache for AI-generated flashcards and quizzes.

    Keyed by `(lesson, feature)` plus `content_hash` (SHA-256 of lesson context
    and prompt version) so unchanged lessons are served without LLM calls or
    burning user quota.
    """

    FEATURE_FLASHCARDS = "flashcards"
    FEATURE_QUIZ = "quiz"
    FEATURE_CHOICES = [
        (FEATURE_FLASHCARDS, "Flashcards"),
        (FEATURE_QUIZ, "Quiz"),
    ]

    lesson = models.ForeignKey(
        "curriculum.Lesson",
        on_delete=models.CASCADE,
        related_name="ai_caches",
    )
    feature = models.CharField(max_length=20, choices=FEATURE_CHOICES)
    content_hash = models.CharField(max_length=64, db_index=True)
    prompt_version = models.CharField(max_length=32, default="v1")
    provider = models.CharField(max_length=32, blank=True)
    model = models.CharField(max_length=120, blank=True)
    payload = models.JSONField()
    hit_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "AI Lesson Cache"
        verbose_name_plural = "AI Lesson Caches"
        constraints = [
            models.UniqueConstraint(
                fields=["lesson", "feature"],
                name="unique_ai_lesson_cache_feature",
            )
        ]

    def __str__(self):
        return f"{self.feature} cache for lesson #{self.lesson_id} ({self.prompt_version})"


class AiUsageLog(models.Model):
    """Audit and cost ledger for every AI generation, cache hit, and rate limit block."""

    FEATURE_FLASHCARDS = AiLessonCache.FEATURE_FLASHCARDS
    FEATURE_QUIZ = AiLessonCache.FEATURE_QUIZ
    FEATURE_CHOICES = AiLessonCache.FEATURE_CHOICES

    STATUS_PENDING = "pending"
    STATUS_SUCCESS = "success"
    STATUS_ERROR = "error"
    STATUS_CACHE_HIT = "cache_hit"
    STATUS_RATE_LIMITED = "rate_limited"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_SUCCESS, "Success"),
        (STATUS_ERROR, "Error"),
        (STATUS_CACHE_HIT, "Cache Hit"),
        (STATUS_RATE_LIMITED, "Rate Limited"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ai_usage_logs",
    )
    lesson = models.ForeignKey(
        "curriculum.Lesson",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ai_usage_logs",
    )
    feature = models.CharField(max_length=20, choices=FEATURE_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, db_index=True)
    cache_hit = models.BooleanField(default=False, db_index=True)
    provider = models.CharField(max_length=32, blank=True, db_index=True)
    model = models.CharField(max_length=120, blank=True)
    key_fingerprint = models.CharField(max_length=16, blank=True, db_index=True)
    prompt_tokens = models.PositiveIntegerField(default=0)
    completion_tokens = models.PositiveIntegerField(default=0)
    total_tokens = models.PositiveIntegerField(default=0)
    estimated_cost_usd = models.DecimalField(
        max_digits=10,
        decimal_places=6,
        default=Decimal("0.000000"),
    )
    latency_ms = models.PositiveIntegerField(default=0)
    error_detail = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "AI Usage Log"
        verbose_name_plural = "AI Usage Logs"
        indexes = [
            models.Index(fields=["user", "created_at"], name="ai_usage_user_created_idx"),
            models.Index(
                fields=["user", "lesson", "feature", "created_at"],
                name="ai_usage_cooldown_idx",
            ),
            models.Index(
                fields=["provider", "key_fingerprint", "created_at"],
                name="ai_usage_key_created_idx",
            ),
        ]

    def __str__(self):
        return f"{self.feature} [{self.status}] user={self.user_id} {self.provider}:{self.key_fingerprint}"
