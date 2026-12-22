# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""
Import Service — batches/bulk_enrollment/import_service.py

Responsibility: Perform all database writes for a validated BulkEnrollmentJob.
- Zero parsing.
- Zero validation.
- Operates inside a single transaction.
- Manually fires cohort auto-enrollment (because bulk_create skips signals).
"""

from django.db import transaction
from django.contrib.auth import get_user_model
from django.db.models import Q

from batches.models import Batch, BatchEnrollment, BulkEnrollmentRow
from batches.services import ensure_cohort_enrollment  # single source of truth

User = get_user_model()


def run_import(job):
    """
    Import all 'valid' rows from *job* into the database.

    Steps:
    1. Load valid BulkEnrollmentRow records for this job.
    2. Bulk-fetch the required User and Batch objects.
    3. Build BatchEnrollment instances.
    4. bulk_create with ignore_conflicts=True (safe re-entrant).
    5. Manually call ensure_cohort_enrollment for every newly created record
       (bulk_create does not fire post_save signals).
    6. Mark rows that were silently skipped (already existed) as 'skipped'.
    7. Persist counts onto the job and mark it as imported.

    Args:
        job (BulkEnrollmentJob): A fully validated, not-yet-imported job.

    Raises:
        ValueError: If the job has already been imported.
    """
    if job.is_imported:
        raise ValueError(f"BulkEnrollmentJob {job.id} has already been imported.")

    valid_rows = list(
        job.rows.filter(status=BulkEnrollmentRow.STATUS_VALID).select_related()
    )

    if not valid_rows:
        _finalise_job(job, enrolled=0, skipped=0)
        return

    # ------------------------------------------------------------------ #
    # Bulk-fetch Users and Batches referenced by valid rows only           #
    # ------------------------------------------------------------------ #
    user_emails = {r.user_email.lower() for r in valid_rows}
    batch_names = {r.batch_name.lower() for r in valid_rows}
    assigner_emails = {r.assigned_by_email.lower() for r in valid_rows}

    user_map = _fetch_users(user_emails)
    assigner_map = _fetch_users(assigner_emails)
    batch_map = _fetch_batches(batch_names)

    # ------------------------------------------------------------------ #
    # Build BatchEnrollment instances                                       #
    # ------------------------------------------------------------------ #
    to_create = []
    row_lookup = {}  # (user_id, batch_id) -> BulkEnrollmentRow

    for row in valid_rows:
        user_obj = user_map.get(row.user_email.lower())
        batch_obj = batch_map.get(row.batch_name.lower())
        assigner_obj = assigner_map.get(row.assigned_by_email.lower())

        if not user_obj or not batch_obj:
            # Extremely unlikely (race condition between validate and import)
            row.status = BulkEnrollmentRow.STATUS_ERROR
            row.message = "Entity disappeared between validation and import (race condition)"
            row.save(update_fields=["status", "message"])
            continue

        enrollment = BatchEnrollment(
            user=user_obj,
            batch=batch_obj,
            assigned_by=assigner_obj,
            notes=row.notes,
        )
        to_create.append(enrollment)
        row_lookup[(user_obj.id, batch_obj.id)] = row

    if not to_create:
        _finalise_job(job, enrolled=0, skipped=0)
        return

    # ------------------------------------------------------------------ #
    # Atomic write                                                          #
    # ------------------------------------------------------------------ #
    with transaction.atomic():
        # ignore_conflicts=True silently skips rows that violate the
        # unique_together constraint (user, batch) — i.e. already enrolled.
        created_objects = BatchEnrollment.objects.bulk_create(
            to_create,
            ignore_conflicts=True,
        )

        # Determine which (user_id, batch_id) pairs were actually inserted
        # by re-querying for the set we attempted to create.
        attempted_keys = set(row_lookup.keys())
        now_existing = set(
            BatchEnrollment.objects.filter(
                user_id__in={k[0] for k in attempted_keys},
                batch_id__in={k[1] for k in attempted_keys},
            ).values_list("user_id", "batch_id")
        )

        # Keys that existed before + keys we just created = now_existing.
        # Keys that were already in DB before our bulk_create are skips.
        pre_existing_keys = attempted_keys - {
            (e.user_id, e.batch_id) for e in created_objects
        }

        enrolled_count = 0
        skipped_count = 0

        for key in attempted_keys:
            row = row_lookup[key]
            if key in pre_existing_keys:
                # Already existed before our insert — mark skipped
                row.status = BulkEnrollmentRow.STATUS_SKIPPED
                row.message = "Already enrolled (detected at import time)"
                row.save(update_fields=["status", "message"])
                skipped_count += 1
            else:
                enrolled_count += 1
                # Fire cohort auto-enrollment manually (signals don't fire on bulk_create)
                user_obj = user_map.get(row.user_email.lower())
                batch_obj = batch_map.get(row.batch_name.lower())
                if user_obj and batch_obj:
                    ensure_cohort_enrollment(user_obj, batch_obj.cohort)

        _finalise_job(job, enrolled=enrolled_count, skipped=skipped_count)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _fetch_users(lowercase_email_set):
    """Return {lowercase_email: User} for the given email set."""
    if not lowercase_email_set:
        return {}
    q = Q()
    for email in lowercase_email_set:
        q |= Q(email__iexact=email)
    return {u.email.lower(): u for u in User.objects.filter(q)}


def _fetch_batches(lowercase_name_set):
    """Return {lowercase_name: Batch} for the given batch name set."""
    if not lowercase_name_set:
        return {}
    q = Q()
    for name in lowercase_name_set:
        q |= Q(name__iexact=name)
    return {b.name.lower(): b for b in Batch.objects.select_related("cohort").filter(q)}


def _finalise_job(job, enrolled, skipped):
    """Persist final counts onto the job and mark it as imported."""
    # failed_count = rows still in 'error' status after import
    failed = job.rows.filter(status=BulkEnrollmentRow.STATUS_ERROR).count()
    job.enrolled_count = enrolled
    job.skipped_count = skipped
    job.failed_count = failed
    job.is_imported = True
    job.status = job.STATUS_COMPLETED
    job.error_message = ""
    job.save(
        update_fields=[
            "enrolled_count",
            "skipped_count",
            "failed_count",
            "is_imported",
            "status",
            "error_message",
        ]
    )
