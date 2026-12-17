# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Staff-only JSON API endpoints for AI key pool cost dashboard & config."""

from decimal import Decimal, InvalidOperation

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response

from .dashboard import build_cost_dashboard_data
from .models import AiRateLimitConfig


@api_view(["GET"])
@permission_classes([IsAdminUser])
def admin_cost_dashboard(request):
    """GET /api/admin/ai/cost-dashboard — return key pool usage, cost, and cache metrics."""
    return Response(build_cost_dashboard_data())


@api_view(["GET", "PATCH"])
@permission_classes([IsAdminUser])
def admin_ai_config(request):
    """GET/PATCH /api/admin/ai/config — inspect or update AI quota/cooldown settings."""
    config = AiRateLimitConfig.get_solo()
    if request.method == "PATCH":
        data = request.data if isinstance(request.data, dict) else {}
        _MAX_INT = 2_147_483_647
        int_fields = ("daily_user_quota", "lesson_cooldown_seconds", "cache_ttl_hours")
        for field in int_fields:
            if field in data:
                if isinstance(data[field], bool):
                    return Response(
                        {"error": f"{field} must be a non-negative integer"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                try:
                    val = int(data[field])
                    if val < 0 or val > _MAX_INT:
                        raise ValueError("out of range")
                except (TypeError, ValueError):
                    return Response(
                        {"error": f"{field} must be a non-negative integer"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                setattr(config, field, val)

        decimal_limits = {
            "daily_user_cost_cap_usd": Decimal("9999.9999"),
            "global_daily_cost_cap_usd": Decimal("999999.9999"),
        }
        for field, max_val in decimal_limits.items():
            if field in data:
                try:
                    val = Decimal(str(data[field]))
                    if not val.is_finite() or val < Decimal("0") or val > max_val:
                        raise ValueError("out of range")
                except (InvalidOperation, TypeError, ValueError):
                    return Response(
                        {"error": f"{field} must be a finite non-negative decimal (max {max_val})"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                setattr(config, field, val.quantize(Decimal("0.0001")))

        if "enforce_limits" in data:
            raw_enforce = data["enforce_limits"]
            if isinstance(raw_enforce, bool):
                config.enforce_limits = raw_enforce
            elif isinstance(raw_enforce, str) and raw_enforce.strip().lower() in ("true", "1", "yes"):
                config.enforce_limits = True
            elif isinstance(raw_enforce, str) and raw_enforce.strip().lower() in ("false", "0", "no"):
                config.enforce_limits = False
            else:
                return Response(
                    {"error": "enforce_limits must be a boolean"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        config.save()

    return Response({
        "daily_user_quota": config.daily_user_quota,
        "lesson_cooldown_seconds": config.lesson_cooldown_seconds,
        "daily_user_cost_cap_usd": str(config.daily_user_cost_cap_usd),
        "global_daily_cost_cap_usd": str(config.global_daily_cost_cap_usd),
        "cache_ttl_hours": config.cache_ttl_hours,
        "enforce_limits": config.enforce_limits,
        "updated_at": config.updated_at.isoformat() if config.updated_at else None,
    })
