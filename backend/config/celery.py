# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Celery application and shared task base class for AlgoQuest."""

import json
import logging
import os

from celery import Celery, Task
from celery.signals import task_failure

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

dead_letter_logger = logging.getLogger('dead_letter')

app = Celery('algoquest')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()


def log_dead_letter(
    *,
    task_name: str,
    task_id: str | None,
    exc: BaseException,
    retries: int = 0,
    args: tuple | list | None = None,
    kwargs: dict | None = None,
    log_args: bool = True,
) -> None:
    """Emit a structured JSON record when a task exhausts all retries."""
    payload = {
        'event': 'task_dead_letter',
        'task_name': task_name,
        'task_id': task_id,
        'retries': retries,
        'error_type': type(exc).__name__,
        'error': str(exc),
    }
    if log_args:
        payload['args'] = repr(args) if args else '()'
        payload['kwargs'] = repr(kwargs) if kwargs else '{}'
    else:
        payload['args'] = '[REDACTED]'
        payload['kwargs'] = '[REDACTED]'
    dead_letter_logger.error(json.dumps(payload, default=str))


class AlgoQuestTask(Task):
    """Base task class with structured dead-letter logging on final failure."""

    abstract = True
    # Subclasses handling secrets (e.g. OTP codes, reset tokens) must set False.
    log_args: bool = True

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        req = self.request if getattr(self, 'request_stack', None) is not None else None
        retries = getattr(req, 'retries', 0)
        log_dead_letter(
            task_name=self.name,
            task_id=task_id,
            exc=exc,
            retries=retries,
            args=args,
            kwargs=kwargs,
            log_args=self.log_args,
        )
        super().on_failure(exc, task_id, args, kwargs, einfo)


app.Task = AlgoQuestTask


@task_failure.connect
def _handle_unmanaged_task_failure(
    sender=None,
    task_id=None,
    exception=None,
    args=None,
    kwargs=None,
    **extra,
):
    """Fallback dead-letter logger for third-party or non-AlgoQuestTask tasks."""
    if isinstance(sender, AlgoQuestTask):
        return
    retries = getattr(getattr(sender, 'request', None), 'retries', 0)
    log_dead_letter(
        task_name=getattr(sender, 'name', str(sender)),
        task_id=task_id,
        exc=exception,
        retries=retries,
        args=args,
        kwargs=kwargs,
        log_args=False,
    )
