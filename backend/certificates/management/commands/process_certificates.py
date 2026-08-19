from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from enrollments.models import Enrollment

from certificates.models import CertificateRequest
from certificates.services import check_and_nudge_halfway, issue_certificate


class Command(BaseCommand):
    help = (
        'Periodic certificate-pipeline tick, intended to run every few minutes via cron: '
        'sends the one-time halfway-completion nudge, and generates certificates for '
        'requests that have cleared the post-approval cooling-off window.'
    )

    def handle(self, *args, **options):
        nudged = 0
        for enrollment in Enrollment.objects.filter(status='active').select_related('user', 'cohort'):
            if check_and_nudge_halfway(enrollment.user, enrollment.cohort):
                nudged += 1

        cutoff = timezone.now() - timedelta(hours=settings.CERTIFICATE_APPROVAL_COOLDOWN_HOURS)
        ready_requests = CertificateRequest.objects.filter(
            status=CertificateRequest.STATUS_APPROVED,
            fully_approved_at__lte=cutoff,
            certificate__isnull=True,
        )
        issued = 0
        for cert_request in ready_requests:
            issue_certificate(cert_request)
            issued += 1

        self.stdout.write(self.style.SUCCESS(
            f'Sent {nudged} halfway nudge(s), issued {issued} certificate(s).'
        ))
