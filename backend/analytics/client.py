# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0

import logging
from typing import Any, Optional

import posthog
from django.conf import settings

logger = logging.getLogger(__name__)

DISTINCT_ID_HEADER = 'X-POSTHOG-DISTINCT-ID'


def configure() -> None:
    """Configure the global PostHog client from Django settings (AppConfig.ready)."""
    enabled = bool(getattr(settings, 'POSTHOG_ENABLED', False))
    posthog.project_api_key = getattr(settings, 'POSTHOG_API_KEY', '') or None
    posthog.host = getattr(settings, 'POSTHOG_HOST', None) or None
    posthog.disabled = not enabled
    posthog.debug = bool(getattr(settings, 'POSTHOG_DEBUG', False))
    posthog.enable_exception_autocapture = False


def _enabled() -> bool:
    return bool(getattr(settings, 'POSTHOG_ENABLED', False))


def _distinct_id(user: Any = None, request: Any = None, distinct_id: Optional[str] = None) -> Optional[str]:
    if distinct_id:
        return str(distinct_id)
    if user is not None and getattr(user, 'pk', None) is not None:
        return str(user.pk)
    if request is not None:
        req_user = getattr(request, 'user', None)
        if req_user is not None and getattr(req_user, 'is_authenticated', False):
            return str(req_user.pk)
        header = request.headers.get(DISTINCT_ID_HEADER)
        if header:
            return header[:200]
    return None


def track(
    event: str,
    *,
    user: Any = None,
    request: Any = None,
    distinct_id: Optional[str] = None,
    properties: Optional[dict] = None,
    groups: Optional[dict] = None,
) -> None:
    """Capture a server-side event. Never raises."""
    if not _enabled():
        return
    try:
        resolved = _distinct_id(user, request, distinct_id)
        props = dict(properties or {})
        props['$lib_source'] = 'backend'
        if resolved is None:
            # No way to attribute the event to a person; don't create a junk profile.
            props['$process_person_profile'] = False
        from .tasks import capture_event_task

        capture_event_task.delay(
            event,
            distinct_id=resolved,
            properties=props,
            groups=groups,
        )
    except Exception:  # noqa: BLE001 - analytics must never break a request
        logger.debug('PostHog capture dispatch failed for %s', event, exc_info=True)


def identify(user: Any, extra: Optional[dict] = None) -> None:
    """Set person properties for ``user``. Called on signup/login. Never raises."""
    if not _enabled() or user is None:
        return
    try:
        props: dict = {
            'role': 'staff' if getattr(user, 'is_staff', False) else 'student',
            'date_joined': user.date_joined.isoformat() if getattr(user, 'date_joined', None) else None,
        }
        if getattr(settings, 'POSTHOG_IDENTIFY_PII', False):
            props['email'] = user.email
            props['name'] = user.get_full_name() or user.username
        props.update(extra or {})
        from .tasks import identify_user_task

        identify_user_task.delay(str(user.pk), props)
    except Exception:  # noqa: BLE001
        logger.debug('PostHog identify dispatch failed', exc_info=True)

