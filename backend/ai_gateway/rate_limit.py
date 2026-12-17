# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Rate limiting, per-lesson cooldown, cost caps, and shared lesson caching."""

from datetime import datetime, time as dt_time, timedelta
from decimal import Decimal
import hashlib
import math

from django.conf import settings

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import F, Q, Sum
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response

from .models import AiLessonCache, AiRateLimitConfig, AiUsageLog
from .services import CompletionResult

User = get_user_model()

_PENDING_GRACE_SECONDS = max(
    180,
    int(getattr(settings, "GROQ_TOTAL_TIMEOUT_SECONDS", 90))
    + int(getattr(settings, "NVIDIA_NIM_TOTAL_TIMEOUT_SECONDS", 90)),
)


class AiLimitExceeded(Exception):
    """Raised when an AI generation request exceeds quota, cooldown, or cost cap."""

    def __init__(
        self,
        *,
        code: str,
        message: str,
        retry_after_seconds: int,
        reset_at: str,
        limit: int | float | str,
        used: int | float | str,
    ):
        super().__init__(message)
        self.code = code
        self.message = message
        self.retry_after_seconds = max(1, int(retry_after_seconds))
        self.reset_at = reset_at
        self.limit = limit
        self.used = used

    def to_response(self) -> Response:
        return Response(
            {
                "error": self.message,
                "code": self.code,
                "limit": self.limit,
                "used": self.used,
                "retry_after_seconds": self.retry_after_seconds,
                "reset_at": self.reset_at,
            },
            status=status.HTTP_429_TOO_MANY_REQUESTS,
            headers={"Retry-After": str(self.retry_after_seconds)},
        )


def format_duration(seconds: int) -> str:
    """Format a duration in seconds into a concise human-readable string."""
    seconds = max(1, int(seconds))
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    parts = []
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    if secs and not hours:
        parts.append(f"{secs}s")
    return " ".join(parts) or "1s"


def compute_content_hash(context_text: str, prompt_version: str) -> str:
    """Return SHA-256 hex digest of prompt version + normalized lesson context."""
    raw = f"{prompt_version}:{context_text}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def get_cached_lesson_payload(
    lesson, feature: str, content_hash: str
) -> AiLessonCache | None:
    """Return a fresh cached AI payload for `(lesson, feature, content_hash)` if enabled."""
    config = AiRateLimitConfig.get_solo()
    if config.cache_ttl_hours <= 0:
        return None

    entry = AiLessonCache.objects.filter(
        lesson=lesson,
        feature=feature,
        content_hash=content_hash,
    ).first()
    if entry is None:
        return None

    cutoff = timezone.now() - timedelta(hours=config.cache_ttl_hours)
    if entry.updated_at < cutoff:
        return None
    return entry


def store_lesson_cache(
    *,
    lesson,
    feature: str,
    content_hash: str,
    prompt_version: str,
    payload: dict,
    provider: str = "",
    model: str = "",
) -> AiLessonCache:
    """Create or refresh the shared lesson cache entry."""
    entry, _ = AiLessonCache.objects.update_or_create(
        lesson=lesson,
        feature=feature,
        defaults={
            "content_hash": content_hash,
            "prompt_version": prompt_version,
            "provider": provider or "",
            "model": model or "",
            "payload": payload,
        },
    )
    return entry


def record_cache_hit(
    *,
    user,
    lesson,
    feature: str,
    cache_entry: AiLessonCache | None = None,
    provider: str = "cache",
    model: str = "",
) -> AiUsageLog:
    """Increment cache hit counter and write a zero-cost cache-hit usage log."""
    if cache_entry is not None:
        AiLessonCache.objects.filter(pk=cache_entry.pk).update(hit_count=F("hit_count") + 1)
        provider = cache_entry.provider or provider
        model = cache_entry.model or model

    return AiUsageLog.objects.create(
        user=user,
        lesson=lesson,
        feature=feature,
        status=AiUsageLog.STATUS_CACHE_HIT,
        cache_hit=True,
        provider=provider,
        model=model,
        estimated_cost_usd=Decimal("0.000000"),
    )


def acquire_ai_slot(user, lesson, feature: str) -> AiUsageLog:
    """Enforce per-lesson cooldown, per-user daily quota, and daily cost caps.

    Reserves a `pending` `AiUsageLog` row inside a short DB transaction so
    concurrent requests from the same user cannot race past the quota.
    """
    now = timezone.now()
    local_now = timezone.localtime(now)
    tz = timezone.get_current_timezone()
    day_start = timezone.make_aware(datetime.combine(local_now.date(), dt_time.min), tz)
    next_reset = timezone.make_aware(
        datetime.combine(local_now.date() + timedelta(days=1), dt_time.min), tz
    )
    reset_str = next_reset.strftime("%Y-%m-%d %H:%M %Z")
    daily_retry_after = max(1, math.ceil((next_reset - local_now).total_seconds()))

    with transaction.atomic():
        # Lock user row on DBs that support row locking to serialize quota checks.
        User.objects.select_for_update().get(pk=user.pk)
        config = AiRateLimitConfig.get_solo()

        if config.enforce_limits:
            # 1. Per-lesson cooldown
            if config.lesson_cooldown_seconds > 0:
                recent_cutoff = now - timedelta(seconds=config.lesson_cooldown_seconds)
                pending_cutoff = now - timedelta(seconds=_PENDING_GRACE_SECONDS)
                last_call = (
                    AiUsageLog.objects.filter(
                        user=user,
                        lesson=lesson,
                        feature=feature,
                        cache_hit=False,
                        created_at__gt=recent_cutoff,
                    )
                    .filter(
                        Q(status=AiUsageLog.STATUS_SUCCESS)
                        | Q(status=AiUsageLog.STATUS_PENDING, created_at__gte=pending_cutoff)
                    )
                    .order_by("-created_at")
                    .first()
                )
                if last_call is not None:
                    cooldown_until = timezone.localtime(
                        last_call.created_at + timedelta(seconds=config.lesson_cooldown_seconds)
                    )
                    retry_after = max(1, math.ceil((cooldown_until - local_now).total_seconds()))
                    raise AiLimitExceeded(
                        code="lesson_cooldown",
                        message=(
                            f"Please wait {format_duration(retry_after)} before regenerating "
                            f"this lesson's {feature} "
                            f"(available at {cooldown_until.strftime('%H:%M %Z')})."
                        ),
                        retry_after_seconds=retry_after,
                        reset_at=cooldown_until.isoformat(),
                        limit=config.lesson_cooldown_seconds,
                        used=1,
                    )

            # 2. Per-user daily quota
            pending_cutoff = now - timedelta(seconds=_PENDING_GRACE_SECONDS)
            used_today = (
                AiUsageLog.objects.filter(
                    user=user,
                    created_at__gte=day_start,
                    cache_hit=False,
                )
                .filter(
                    Q(status=AiUsageLog.STATUS_SUCCESS)
                    | Q(status=AiUsageLog.STATUS_PENDING, created_at__gte=pending_cutoff)
                )
                .count()
            )
            if used_today >= config.daily_user_quota:
                raise AiLimitExceeded(
                    code="daily_quota_exceeded",
                    message=(
                        f"Daily AI generation limit reached ({used_today}/{config.daily_user_quota}). "
                        f"Try again in {format_duration(daily_retry_after)} (resets at {reset_str})."
                    ),
                    retry_after_seconds=daily_retry_after,
                    reset_at=next_reset.isoformat(),
                    limit=config.daily_user_quota,
                    used=used_today,
                )

            # 3. Per-user daily cost cap (includes billed error responses that consumed tokens)
            if config.daily_user_cost_cap_usd > Decimal("0"):
                user_spend = (
                    AiUsageLog.objects.filter(
                        user=user,
                        created_at__gte=day_start,
                        cache_hit=False,
                        status__in=(AiUsageLog.STATUS_SUCCESS, AiUsageLog.STATUS_ERROR),
                    ).aggregate(total=Sum("estimated_cost_usd"))["total"]
                    or Decimal("0")
                )
                if user_spend >= config.daily_user_cost_cap_usd:
                    raise AiLimitExceeded(
                        code="daily_cost_cap_exceeded",
                        message=(
                            f"Your daily AI usage budget has been reached. "
                            f"Try again in {format_duration(daily_retry_after)} (resets at {reset_str})."
                        ),
                        retry_after_seconds=daily_retry_after,
                        reset_at=next_reset.isoformat(),
                        limit=str(config.daily_user_cost_cap_usd),
                        used=str(user_spend),
                    )

            # 4. Global daily cost cap (serialize across users via singleton config row lock)
            if config.global_daily_cost_cap_usd > Decimal("0"):
                AiRateLimitConfig.objects.select_for_update().get(pk=config.pk)
                global_spend = (
                    AiUsageLog.objects.filter(
                        created_at__gte=day_start,
                        cache_hit=False,
                        status__in=(AiUsageLog.STATUS_SUCCESS, AiUsageLog.STATUS_ERROR),
                    ).aggregate(total=Sum("estimated_cost_usd"))["total"]
                    or Decimal("0")
                )
                if global_spend >= config.global_daily_cost_cap_usd:
                    raise AiLimitExceeded(
                        code="global_cost_cap_exceeded",
                        message=(
                            f"AI generation is temporarily paused due to daily capacity limits. "
                            f"Try again in {format_duration(daily_retry_after)} (resets at {reset_str})."
                        ),
                        retry_after_seconds=daily_retry_after,
                        reset_at=next_reset.isoformat(),
                        limit=str(config.global_daily_cost_cap_usd),
                        used=str(global_spend),
                    )

        return AiUsageLog.objects.create(
            user=user,
            lesson=lesson,
            feature=feature,
            status=AiUsageLog.STATUS_PENDING,
        )


def finalize_ai_slot(
    log_entry: AiUsageLog,
    *,
    status_value: str,
    meta: CompletionResult | None = None,
    error_detail: str = "",
) -> AiUsageLog:
    """Update a reserved `AiUsageLog` row after the LLM call finishes or fails."""
    log_entry.status = status_value
    if meta is not None:
        log_entry.provider = meta.provider
        log_entry.model = meta.model
        log_entry.key_fingerprint = meta.key_fingerprint
        log_entry.prompt_tokens = meta.prompt_tokens
        log_entry.completion_tokens = meta.completion_tokens
        log_entry.total_tokens = meta.total_tokens
        log_entry.estimated_cost_usd = meta.estimated_cost_usd
        log_entry.latency_ms = meta.latency_ms
    if error_detail:
        log_entry.error_detail = str(error_detail)[:255]
    log_entry.save(
        update_fields=[
            "status",
            "provider",
            "model",
            "key_fingerprint",
            "prompt_tokens",
            "completion_tokens",
            "total_tokens",
            "estimated_cost_usd",
            "latency_ms",
            "error_detail",
        ]
    )
    return log_entry


def record_rate_limit_block(
    *, user, lesson, feature: str, exc: AiLimitExceeded
) -> AiUsageLog:
    """Record a rejected (429) AI request for observability."""
    return AiUsageLog.objects.create(
        user=user,
        lesson=lesson,
        feature=feature,
        status=AiUsageLog.STATUS_RATE_LIMITED,
        error_detail=f"{exc.code}: {exc.message}"[:255],
    )
