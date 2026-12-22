# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Background tasks for PostHog analytics delivery."""

from celery import shared_task

from config.celery import AlgoQuestTask


@shared_task(
    base=AlgoQuestTask,
    bind=True,
    ignore_result=True,
    autoretry_for=(Exception,),
    retry_backoff=5,
    retry_backoff_max=120,
    retry_jitter=True,
    max_retries=3,
)
def capture_event_task(
    self,
    event: str,
    distinct_id: str | None = None,
    properties: dict | None = None,
    groups: dict | None = None,
) -> None:
    """Deliver a server-side PostHog event off the request path."""
    from . import client

    kwargs: dict = {'distinct_id': distinct_id, 'properties': properties or {}}
    if groups:
        kwargs['groups'] = groups
    client.posthog.capture(event, **kwargs)


@shared_task(
    base=AlgoQuestTask,
    bind=True,
    ignore_result=True,
    autoretry_for=(Exception,),
    retry_backoff=5,
    retry_backoff_max=120,
    retry_jitter=True,
    max_retries=3,
)
def identify_user_task(self, distinct_id: str, properties: dict) -> None:
    """Deliver a PostHog identify call off the request path."""
    from . import client

    client.posthog.set(distinct_id=distinct_id, properties=properties)
