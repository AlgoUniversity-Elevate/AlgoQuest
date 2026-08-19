"""
Shared business-logic services for the batches app.

Keeping logic here (instead of inline in signals/admin/views) means it can be
called from signals, the bulk-import service, and any future caller without
duplication.
"""

from django.contrib.auth import get_user_model

User = get_user_model()


def ensure_cohort_enrollment(user, cohort):
    """
    Create an active Enrollment for *cohort* on behalf of *user* if one does
    not already exist.

    This is the single source of truth for "auto-enroll in parent cohort when
    a student is assigned to a batch".  The post_save signal on BatchEnrollment
    delegates here; the bulk-import service also calls this so that
    bulk_create (which skips signals) doesn't leave cohort enrollments missing.

    Args:
        user: User instance to enroll.
        cohort: Cohort instance to enroll into.
    """
    from enrollments.models import Enrollment

    Enrollment.objects.get_or_create(
        user=user,
        cohort=cohort,
        defaults={"amount": 0, "status": "active"},
    )


def can_assign_students(user):
    """
    Return True if *user* is allowed to assign students to batches.

    Mirrors the IsAdminUser permission used on all admin-facing API views in
    this project (is_staff=True).  Having a single callable here means there
    is one place to update if the permission model ever changes.

    Args:
        user: User instance to check.

    Returns:
        bool
    """
    return bool(user and user.is_active and user.is_staff)
