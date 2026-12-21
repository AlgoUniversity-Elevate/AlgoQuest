# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Aggregation helpers for the AI gateway key pool and cost dashboard."""

from datetime import datetime, time as dt_time, timedelta
from decimal import Decimal

from django.conf import settings
from django.db.models import Avg, Count, Q, Sum
from django.utils import timezone

from .exceptions import NoKeysConfiguredError
from .key_pool import get_groq_pool, get_nim_pool, key_fingerprint
from .models import AiLessonCache, AiRateLimitConfig, AiUsageLog


def _live_pool_status() -> dict[tuple[str, str], dict]:
    """Return `{ (provider, fingerprint): status_dict }` across configured pools."""
    statuses: dict[tuple[str, str], dict] = {}
    for provider, pool_fn, raw_keys in (
        ("groq", get_groq_pool, getattr(settings, "GROQ_API_KEYS", [])),
        ("nim", get_nim_pool, getattr(settings, "NVIDIA_NIM_API_KEYS", [])),
    ):
        try:
            for item in pool_fn().status_snapshot():
                statuses[(provider, item["fingerprint"])] = {
                    **item,
                    "configured": True,
                }
        except NoKeysConfiguredError:
            for key in raw_keys:
                fp = key_fingerprint(key)
                statuses[(provider, fp)] = {
                    "fingerprint": fp,
                    "cooling_down": False,
                    "cooldown_remaining_seconds": 0,
                    "configured": True,
                }
    return statuses


def build_cost_dashboard_data() -> dict:
    """Compute summary, per-key pool stats, provider totals, and top users."""
    now = timezone.now()
    local_now = timezone.localtime(now)
    tz = timezone.get_current_timezone()
    day_start = timezone.make_aware(datetime.combine(local_now.date(), dt_time.min), tz)
    seven_days_ago = now - timedelta(days=7)
    thirty_days_ago = now - timedelta(days=30)

    config = AiRateLimitConfig.get_solo()

    agg = AiUsageLog.objects.aggregate(
        total_requests=Count("id"),
        live_success=Count("id", filter=Q(cache_hit=False, status=AiUsageLog.STATUS_SUCCESS)),
        cache_hits=Count("id", filter=Q(cache_hit=True)),
        rate_limited=Count("id", filter=Q(status=AiUsageLog.STATUS_RATE_LIMITED)),
        errors=Count("id", filter=Q(status=AiUsageLog.STATUS_ERROR)),
        total_tokens=Sum("total_tokens"),
        total_cost=Sum("estimated_cost_usd"),
        today_cost=Sum("estimated_cost_usd", filter=Q(created_at__gte=day_start)),
        today_live_calls=Count(
            "id",
            filter=Q(created_at__gte=day_start, cache_hit=False, status=AiUsageLog.STATUS_SUCCESS),
        ),
        seven_day_cost=Sum("estimated_cost_usd", filter=Q(created_at__gte=seven_days_ago)),
        thirty_day_cost=Sum("estimated_cost_usd", filter=Q(created_at__gte=thirty_days_ago)),
        avg_live_cost=Avg(
            "estimated_cost_usd",
            filter=Q(cache_hit=False, status=AiUsageLog.STATUS_SUCCESS),
        ),
    )

    live_success = agg["live_success"] or 0
    cache_hits = agg["cache_hits"] or 0
    denom = live_success + cache_hits
    cache_hit_rate = round((cache_hits / denom) * 100, 1) if denom else 0.0
    avg_live_cost = agg["avg_live_cost"] or Decimal("0")
    est_savings = (Decimal(cache_hits) * Decimal(avg_live_cost)).quantize(Decimal("0.000001"))

    # Per-key aggregation
    key_rows_qs = (
        AiUsageLog.objects.filter(cache_hit=False)
        .exclude(provider="")
        .values("provider", "key_fingerprint")
        .annotate(
            total_calls=Count("id"),
            success_calls=Count("id", filter=Q(status=AiUsageLog.STATUS_SUCCESS)),
            error_calls=Count("id", filter=Q(status=AiUsageLog.STATUS_ERROR)),
            today_calls=Count("id", filter=Q(created_at__gte=day_start, status=AiUsageLog.STATUS_SUCCESS)),
            seven_day_calls=Count("id", filter=Q(created_at__gte=seven_days_ago, status=AiUsageLog.STATUS_SUCCESS)),
            prompt_tokens=Sum("prompt_tokens"),
            completion_tokens=Sum("completion_tokens"),
            total_tokens=Sum("total_tokens"),
            total_cost_usd=Sum("estimated_cost_usd"),
            today_cost_usd=Sum("estimated_cost_usd", filter=Q(created_at__gte=day_start)),
        )
        .order_by("provider", "key_fingerprint")
    )

    pool_status = _live_pool_status()
    seen_keys: set[tuple[str, str]] = set()
    keys_data = []

    for row in key_rows_qs:
        pair = (row["provider"], row["key_fingerprint"])
        seen_keys.add(pair)
        live = pool_status.get(pair, {})
        keys_data.append({
            "provider": row["provider"],
            "key_fingerprint": row["key_fingerprint"] or "unattributed",
            "configured": live.get("configured", False),
            "cooling_down": live.get("cooling_down", False),
            "cooldown_remaining_seconds": live.get("cooldown_remaining_seconds", 0),
            "total_calls": row["total_calls"] or 0,
            "success_calls": row["success_calls"] or 0,
            "error_calls": row["error_calls"] or 0,
            "today_calls": row["today_calls"] or 0,
            "seven_day_calls": row["seven_day_calls"] or 0,
            "prompt_tokens": row["prompt_tokens"] or 0,
            "completion_tokens": row["completion_tokens"] or 0,
            "total_tokens": row["total_tokens"] or 0,
            "total_cost_usd": str((row["total_cost_usd"] or Decimal("0")).quantize(Decimal("0.000001"))),
            "today_cost_usd": str((row["today_cost_usd"] or Decimal("0")).quantize(Decimal("0.000001"))),
        })

    # Include configured keys with 0 logged calls so admins see full pool inventory.
    for (provider, fp), live in sorted(pool_status.items()):
        if (provider, fp) in seen_keys:
            continue
        keys_data.append({
            "provider": provider,
            "key_fingerprint": fp,
            "configured": True,
            "cooling_down": live.get("cooling_down", False),
            "cooldown_remaining_seconds": live.get("cooldown_remaining_seconds", 0),
            "total_calls": 0,
            "success_calls": 0,
            "error_calls": 0,
            "today_calls": 0,
            "seven_day_calls": 0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "total_cost_usd": "0.000000",
            "today_cost_usd": "0.000000",
        })

    # Provider summary
    provider_rows = (
        AiUsageLog.objects.filter(cache_hit=False)
        .exclude(provider="")
        .values("provider")
        .annotate(
            calls=Count("id", filter=Q(status=AiUsageLog.STATUS_SUCCESS)),
            errors=Count("id", filter=Q(status=AiUsageLog.STATUS_ERROR)),
            total_tokens=Sum("total_tokens"),
            total_cost_usd=Sum("estimated_cost_usd"),
        )
        .order_by("provider")
    )
    providers_data = [
        {
            "provider": r["provider"],
            "calls": r["calls"] or 0,
            "errors": r["errors"] or 0,
            "total_tokens": r["total_tokens"] or 0,
            "total_cost_usd": str((r["total_cost_usd"] or Decimal("0")).quantize(Decimal("0.000001"))),
        }
        for r in provider_rows
    ]

    # Top users today
    top_users_qs = (
        AiUsageLog.objects.filter(created_at__gte=day_start, user__isnull=False)
        .values("user_id", "user__email")
        .annotate(
            live_calls=Count("id", filter=Q(cache_hit=False, status=AiUsageLog.STATUS_SUCCESS)),
            cache_hits=Count("id", filter=Q(cache_hit=True)),
            rate_limited=Count("id", filter=Q(status=AiUsageLog.STATUS_RATE_LIMITED)),
            total_tokens=Sum("total_tokens"),
            today_cost_usd=Sum("estimated_cost_usd"),
        )
        .order_by("-today_cost_usd", "-live_calls")[:10]
    )
    top_users = [
        {
            "user_id": u["user_id"],
            "email": u["user__email"] or f"user#{u['user_id']}",
            "live_calls": u["live_calls"] or 0,
            "cache_hits": u["cache_hits"] or 0,
            "rate_limited": u["rate_limited"] or 0,
            "total_tokens": u["total_tokens"] or 0,
            "today_cost_usd": str((u["today_cost_usd"] or Decimal("0")).quantize(Decimal("0.000001"))),
        }
        for u in top_users_qs
    ]

    return {
        "config": {
            "id": config.pk,
            "daily_user_quota": config.daily_user_quota,
            "lesson_cooldown_seconds": config.lesson_cooldown_seconds,
            "daily_user_cost_cap_usd": str(config.daily_user_cost_cap_usd),
            "global_daily_cost_cap_usd": str(config.global_daily_cost_cap_usd),
            "cache_ttl_hours": config.cache_ttl_hours,
            "enforce_limits": config.enforce_limits,
        },
        "summary": {
            "total_requests": agg["total_requests"] or 0,
            "live_calls": live_success,
            "cache_hits": cache_hits,
            "cache_hit_rate_pct": cache_hit_rate,
            "rate_limited_count": agg["rate_limited"] or 0,
            "error_count": agg["errors"] or 0,
            "total_tokens": agg["total_tokens"] or 0,
            "today_live_calls": agg["today_live_calls"] or 0,
            "today_cost_usd": str((agg["today_cost"] or Decimal("0")).quantize(Decimal("0.000001"))),
            "seven_day_cost_usd": str((agg["seven_day_cost"] or Decimal("0")).quantize(Decimal("0.000001"))),
            "thirty_day_cost_usd": str((agg["thirty_day_cost"] or Decimal("0")).quantize(Decimal("0.000001"))),
            "total_cost_usd": str((agg["total_cost"] or Decimal("0")).quantize(Decimal("0.000001"))),
            "estimated_savings_usd": str(est_savings),
            "cached_lessons_count": AiLessonCache.objects.count(),
        },
        "providers": providers_data,
        "keys": keys_data,
        "top_users_today": top_users,
    }
