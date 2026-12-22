# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""
Admin bulk enrollment views — batches/admin_bulk_views.py

Six views implementing the upload → preview → confirm → result flow,
plus sample CSV download and error report download.

Security model:
  These views are registered via BatchEnrollmentAdmin.get_urls() which wraps
  every view with admin_site.admin_view(). That wrapper already enforces:
    - User must be logged in.
    - User must have is_staff=True.
    - CSRF protection.
  Additionally each view performs an explicit has_add_permission check to
  enforce the 'batches.add_batchenrollment' permission, matching what the
  normal Django Admin "Add" button does.

URL namespace: all registered under admin:batches_batchenrollment_*
"""

import csv
import logging
import uuid

from django.contrib import messages
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .bulk_enrollment.csv_parser import CSVParseError, parse_csv
from .bulk_enrollment.forms import BulkEnrollCSVForm
from .bulk_enrollment.validators import validate_rows
from .models import BulkEnrollmentJob, BulkEnrollmentRow
from .tasks import run_bulk_enrollment_import_task

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Permission helper
# ---------------------------------------------------------------------------

def _check_permission(request):
    """
    Return True if the current user may use the bulk enroll feature.
    Mirrors the 'add_batchenrollment' permission that gates the normal Add button.
    This is the only permission check needed — admin_site.admin_view() already
    handles the is_staff / login requirement.
    """
    return request.user.has_perm("batches.add_batchenrollment")


# ---------------------------------------------------------------------------
# Shared context helper
# ---------------------------------------------------------------------------

def _base_context(request, admin_site, title):
    """Return the base admin context dict for a custom admin page."""
    ctx = admin_site.each_context(request)
    ctx["title"] = title
    ctx["opts"] = {
        "app_label": "batches",
        "model_name": "batchenrollment",
        "verbose_name": "Batch Enrollment",
        "verbose_name_plural": "Batch Enrollments",
        "app_config": None,
    }
    return ctx


# ---------------------------------------------------------------------------
# View 1 — Upload page  GET/POST
# ---------------------------------------------------------------------------

def bulk_enroll_upload(request, admin_site):
    """
    GET  — Render the CSV upload form.
    POST — Parse and validate the CSV; create BulkEnrollmentJob + rows;
           redirect to the preview page.
    """
    if not _check_permission(request):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied

    ctx = _base_context(request, admin_site, "Bulk Enroll Students")
    ctx["changelist_url"] = reverse("admin:batches_batchenrollment_changelist")
    ctx["sample_csv_url"] = reverse("admin:batches_bulk_enroll_sample_csv")

    if request.method == "GET":
        ctx["form"] = BulkEnrollCSVForm()
        return render(request, "admin/batches/bulk_enroll_upload.html", ctx)

    # POST — process upload
    form = BulkEnrollCSVForm(request.POST, request.FILES)
    if not form.is_valid():
        ctx["form"] = form
        return render(request, "admin/batches/bulk_enroll_upload.html", ctx)

    uploaded_file = form.cleaned_data["csv_file"]

    try:
        parsed_rows = parse_csv(uploaded_file)
    except CSVParseError as exc:
        messages.error(request, str(exc))
        ctx["form"] = form
        return render(request, "admin/batches/bulk_enroll_upload.html", ctx)

    # Validate all rows (bulk DB lookups — no writes)
    validated_rows = validate_rows(parsed_rows)

    # Persist job + rows to DB
    job = BulkEnrollmentJob.objects.create(created_by=request.user)
    BulkEnrollmentRow.objects.bulk_create([
        BulkEnrollmentRow(
            job=job,
            row_number=row["row_num"],
            user_email=row["user"],
            batch_name=row["batch"],
            assigned_by_email=row["assigned_by"],
            notes=row["notes"],
            status=row["status"],
            message=row["message"],
        )
        for row in validated_rows
    ])

    return redirect(
        reverse("admin:batches_bulk_enroll_preview", kwargs={"job_id": job.id})
    )


# ---------------------------------------------------------------------------
# View 2 — Preview page  GET
# ---------------------------------------------------------------------------

def bulk_enroll_preview(request, admin_site, job_id):
    """
    Display the validated rows for admin review before any DB changes.
    The job must belong to the current user and must not already be imported.
    """
    if not _check_permission(request):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied

    job = get_object_or_404(BulkEnrollmentJob, id=job_id, created_by=request.user)

    if job.is_imported or job.status in (
        BulkEnrollmentJob.STATUS_QUEUED,
        BulkEnrollmentJob.STATUS_PROCESSING,
        BulkEnrollmentJob.STATUS_COMPLETED,
    ):
        return redirect(
            reverse("admin:batches_bulk_enroll_result", kwargs={"job_id": job.id})
        )

    rows = job.rows.all()
    total = rows.count()
    valid_count = rows.filter(status=BulkEnrollmentRow.STATUS_VALID).count()
    skipped_count = rows.filter(status=BulkEnrollmentRow.STATUS_SKIPPED).count()
    error_count = rows.filter(status=BulkEnrollmentRow.STATUS_ERROR).count()

    ctx = _base_context(request, admin_site, "Bulk Enroll Students — Preview")
    ctx.update(
        {
            "job": job,
            "rows": rows,
            "total": total,
            "valid_count": valid_count,
            "skipped_count": skipped_count,
            "error_count": error_count,
            "confirm_url": reverse(
                "admin:batches_bulk_enroll_confirm", kwargs={"job_id": job.id}
            ),
            "upload_url": reverse("admin:batches_bulk_enroll_upload"),
            "changelist_url": reverse("admin:batches_batchenrollment_changelist"),
        }
    )
    return render(request, "admin/batches/bulk_enroll_preview.html", ctx)


# ---------------------------------------------------------------------------
# View 3 — Confirm (POST only) — triggers the import
# ---------------------------------------------------------------------------

@require_POST
def bulk_enroll_confirm(request, admin_site, job_id):
    """
    POST only — run the import service for the given job, then redirect to
    the result page.  Idempotent: re-posting a completed job redirects to
    its result without re-running the import.
    """
    if not _check_permission(request):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied

    job = get_object_or_404(BulkEnrollmentJob, id=job_id, created_by=request.user)

    if not job.is_imported and job.status not in (
        BulkEnrollmentJob.STATUS_QUEUED,
        BulkEnrollmentJob.STATUS_PROCESSING,
        BulkEnrollmentJob.STATUS_COMPLETED,
    ):
        task_id = str(uuid.uuid4())
        updated = BulkEnrollmentJob.objects.filter(
            id=job.id,
            is_imported=False,
            status__in=(
                BulkEnrollmentJob.STATUS_PENDING,
                BulkEnrollmentJob.STATUS_FAILED,
            ),
        ).update(
            status=BulkEnrollmentJob.STATUS_QUEUED,
            task_id=task_id,
            error_message="",
        )
        if updated:
            job_id_str = str(job.id)

            def _enqueue_import():
                try:
                    run_bulk_enrollment_import_task.apply_async(
                        args=(job_id_str,),
                        task_id=task_id,
                    )
                except Exception as exc:
                    logger.exception(
                        "Failed to enqueue bulk enrollment import for job %s",
                        job_id_str,
                    )
                    BulkEnrollmentJob.objects.filter(
                        id=job_id_str,
                        is_imported=False,
                    ).update(
                        status=BulkEnrollmentJob.STATUS_FAILED,
                        error_message=f"Could not queue background import: {exc}"[:1000],
                    )

            transaction.on_commit(_enqueue_import)
            messages.info(
                request,
                "Bulk enrollment import has been queued and is running in the background.",
            )

    return redirect(
        reverse("admin:batches_bulk_enroll_result", kwargs={"job_id": job.id})
    )


# ---------------------------------------------------------------------------
# View 4 — Result page  GET
# ---------------------------------------------------------------------------

def bulk_enroll_result(request, admin_site, job_id):
    """Display the import summary after a completed import."""
    if not _check_permission(request):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied

    job = get_object_or_404(BulkEnrollmentJob, id=job_id, created_by=request.user)

    title_by_status = {
        BulkEnrollmentJob.STATUS_QUEUED: "Bulk Enroll Students — Import Queued",
        BulkEnrollmentJob.STATUS_PROCESSING: "Bulk Enroll Students — Import In Progress",
        BulkEnrollmentJob.STATUS_FAILED: "Bulk Enroll Students — Import Failed",
    }
    ctx = _base_context(
        request,
        admin_site,
        title_by_status.get(job.status, "Bulk Enroll Students — Import Complete"),
    )
    in_progress = job.status in (
        BulkEnrollmentJob.STATUS_QUEUED,
        BulkEnrollmentJob.STATUS_PROCESSING,
    )
    ctx.update(
        {
            "job": job,
            "in_progress": in_progress,
            "changelist_url": reverse("admin:batches_batchenrollment_changelist"),
            "preview_url": reverse(
                "admin:batches_bulk_enroll_preview", kwargs={"job_id": job.id}
            ),
            "error_report_url": reverse(
                "admin:batches_bulk_enroll_error_report", kwargs={"job_id": job.id}
            ),
            "has_errors": job.rows.filter(
                status__in=[BulkEnrollmentRow.STATUS_ERROR, BulkEnrollmentRow.STATUS_SKIPPED]
            ).exists(),
        }
    )
    return render(request, "admin/batches/bulk_enroll_result.html", ctx)


# ---------------------------------------------------------------------------
# View 5 — Sample CSV download  GET
# ---------------------------------------------------------------------------

def bulk_enroll_sample_csv(request, admin_site):
    """Stream a sample CSV file demonstrating the expected format."""
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="bulk_enroll_sample.csv"'

    writer = csv.writer(response)
    writer.writerow(["user", "batch", "assigned_by", "notes"])
    writer.writerow(["student1@example.com", "backend-batch", "admin@example.com", "Scholarship"])
    writer.writerow(["student2@example.com", "react-batch", "admin@example.com", ""])
    writer.writerow(["student3@example.com", "python-batch", "mentor@example.com", "Transferred"])

    return response


# ---------------------------------------------------------------------------
# View 6 — Error report CSV download  GET
# ---------------------------------------------------------------------------

def bulk_enroll_error_report(request, admin_site, job_id):
    """
    Stream a CSV containing all error and skipped rows from the given job.
    Available both before and after import.
    """
    if not _check_permission(request):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied

    job = get_object_or_404(BulkEnrollmentJob, id=job_id, created_by=request.user)

    error_rows = job.rows.filter(
        status__in=[BulkEnrollmentRow.STATUS_ERROR, BulkEnrollmentRow.STATUS_SKIPPED]
    ).order_by("row_number")

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = (
        f'attachment; filename="bulk_enroll_errors_{job_id}.csv"'
    )

    writer = csv.writer(response)
    writer.writerow(["row_number", "user", "batch", "assigned_by", "status", "error"])
    for row in error_rows:
        writer.writerow([
            row.row_number,
            row.user_email,
            row.batch_name,
            row.assigned_by_email,
            row.status,
            row.message,
        ])

    return response
