# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Background tasks for bulk CSV enrollment imports."""

import logging

from celery import shared_task
from django.core.exceptions import ValidationError
from django.db import InterfaceError, OperationalError

from config.celery import AlgoQuestTask

from .bulk_enrollment.import_service import run_import
from .models import BulkEnrollmentJob

logger = logging.getLogger(__name__)


class BulkImportTask(AlgoQuestTask):
    """Base task that records terminal failures on BulkEnrollmentJob."""

    abstract = True

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        job_id = args[0] if args else kwargs.get('job_id')
        if job_id:
            try:
                BulkEnrollmentJob.objects.filter(id=job_id, is_imported=False).update(
                    status=BulkEnrollmentJob.STATUS_FAILED,
                    error_message=str(exc)[:1000],
                )
            except (ValidationError, ValueError, OperationalError, InterfaceError):
                logger.exception(
                    'Failed to record failure state on BulkEnrollmentJob %r',
                    job_id,
                )
        super().on_failure(exc, task_id, args, kwargs, einfo)


@shared_task(
    base=BulkImportTask,
    bind=True,
    autoretry_for=(OperationalError, InterfaceError),
    retry_backoff=5,
    retry_backoff_max=120,
    retry_jitter=True,
    max_retries=3,
)
def run_bulk_enrollment_import_task(self, job_id: str) -> dict:
    """Execute a validated BulkEnrollmentJob asynchronously."""
    job = BulkEnrollmentJob.objects.filter(id=job_id).first()
    if job is None:
        logger.warning('BulkEnrollmentJob %s not found; skipping import task', job_id)
        return {'status': 'missing', 'job_id': job_id}

    if job.is_imported or job.status == BulkEnrollmentJob.STATUS_COMPLETED:
        logger.info('BulkEnrollmentJob %s already imported; skipping', job_id)
        return {
            'status': BulkEnrollmentJob.STATUS_COMPLETED,
            'job_id': str(job.id),
            'enrolled': job.enrolled_count,
            'skipped': job.skipped_count,
            'failed': job.failed_count,
        }

    job.status = BulkEnrollmentJob.STATUS_PROCESSING
    job.error_message = ''
    job.save(update_fields=['status', 'error_message'])

    run_import(job)
    return {
        'status': job.status,
        'job_id': str(job.id),
        'enrolled': job.enrolled_count,
        'skipped': job.skipped_count,
        'failed': job.failed_count,
    }
