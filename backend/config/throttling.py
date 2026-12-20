# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Per-IP throttles for unauthenticated auth endpoints (login, OTP, password reset).

Rates are set in settings.REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'].
NOTE: counters live in Django's cache. The default per-process cache is not
shared between gunicorn workers; configure a shared cache (e.g. Redis) in
production for accurate limits.
"""
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle


class AuthRateThrottle(AnonRateThrottle):
    scope = 'auth'


class OtpRateThrottle(AnonRateThrottle):
    scope = 'otp'


class AiRateThrottle(UserRateThrottle):
    """Per-user limit on endpoints that call the paid AI gateway."""
    scope = 'ai'


class CodeSubmissionThrottle(UserRateThrottle):
    """Per-user limit on coding problem run/submit executions."""
    scope = 'submission'
