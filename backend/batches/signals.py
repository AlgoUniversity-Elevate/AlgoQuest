from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import BatchEnrollment


@receiver(post_save, sender=BatchEnrollment)
def auto_enroll_in_cohort(sender, instance, created, **kwargs):
    """
    When a student is assigned to a batch, automatically create an active
    Enrollment for the parent cohort if one doesn't already exist.

    Delegates to services.ensure_cohort_enrollment so the logic lives in
    exactly one place (the bulk-import path calls the same service directly,
    because bulk_create does not fire post_save signals).
    """
    if not created:
        return

    from .services import ensure_cohort_enrollment

    ensure_cohort_enrollment(instance.user, instance.batch.cohort)
