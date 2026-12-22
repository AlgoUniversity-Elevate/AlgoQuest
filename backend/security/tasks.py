# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Background tasks for security alert notifications."""

import logging
import smtplib

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

from config.celery import AlgoQuestTask

from .models import SecurityEvent

logger = logging.getLogger(__name__)

TRANSIENT_EMAIL_ERRORS = (smtplib.SMTPException, OSError, TimeoutError)


class SecurityEmailTask(AlgoQuestTask):
    abstract = True
    log_args = False


@shared_task(
    base=SecurityEmailTask,
    bind=True,
    ignore_result=True,
    autoretry_for=TRANSIENT_EMAIL_ERRORS,
    retry_backoff=10,
    retry_backoff_max=120,
    retry_jitter=True,
    max_retries=3,
)
def send_security_alert_email_task(self, event_id: int) -> None:
    """Send an email notification to security admins for a logged event."""
    if not settings.SECURITY_ADMIN_EMAILS:
        return

    event = SecurityEvent.objects.select_related('user').filter(pk=event_id).first()
    if event is None:
        return

    send_mail(
        subject=f'[Security Alert] {event.get_event_type_display()} — {event.user.email}',
        message=(
            f'User: {event.user.email}\n'
            f'Event: {event.get_event_type_display()} ({event.event_type})\n'
            f"Cohort: {event.cohort_slug or '—'}\n"
            f"Lesson ID: {event.lesson_id or '—'}\n"
            f"IP address: {event.ip_address or 'unknown'}\n"
            f"User agent: {event.user_agent or 'unknown'}\n"
            f'Timestamp: {event.timestamp:%Y-%m-%d %H:%M:%S %Z}\n'
            f'Metadata: {event.metadata}\n'
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=settings.SECURITY_ADMIN_EMAILS,
        fail_silently=False,
    )
