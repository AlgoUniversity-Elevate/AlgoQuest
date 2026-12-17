# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Per-IP and per-user throttles for auth, OTP, and AI endpoints.

Rates are set in settings.REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'].
NOTE: counters live in Django's cache. The default per-process cache is not
shared between gunicorn workers; configure a shared cache (e.g. Redis) in
production for accurate limits.
"""
from rest_framework.throttling import SimpleRateThrottle, UserRateThrottle


class IPRateThrottle(SimpleRateThrottle):
    """Throttle by client IP even if the request carries a valid Bearer token."""

    def get_cache_key(self, request, view):
        return self.cache_format % {
            'scope': self.scope,
            'ident': self.get_ident(request),
        }


class AuthRateThrottle(IPRateThrottle):
    scope = 'auth'


class LoginRateThrottle(IPRateThrottle):
    scope = 'login'


class SignupRateThrottle(IPRateThrottle):
    scope = 'signup'


class OtpRateThrottle(IPRateThrottle):
    scope = 'otp'


class AiRateThrottle(UserRateThrottle):
    """Per-user limit on endpoints that call the paid AI gateway."""
    scope = 'ai'
