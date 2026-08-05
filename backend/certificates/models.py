import uuid

from django.conf import settings
from django.contrib.auth.models import Group
from django.db import models


class ApprovalStage(models.Model):
    """A configurable step in the certificate approval chain. Rows here — not code —
    define how many stages exist, their order, and who may act on each one. Adding,
    reordering, or retiring a stage is a Django-admin data change, not a deploy."""
    name = models.CharField(max_length=100, help_text='e.g. "Mentor Tech Approval", "RM Systems Approval"')
    order = models.PositiveIntegerField(unique=True, help_text='Lower runs first. A stage is only actionable once every lower-order active stage is approved.')
    approver_group = models.ForeignKey(
        Group, on_delete=models.PROTECT, related_name='certificate_approval_stages',
        help_text='Users in this Django Group may approve/reject this stage.',
    )
    is_active = models.BooleanField(default=True, help_text='Inactive stages are skipped without deleting history.')

    class Meta:
        db_table = 'certificate_approval_stages'
        ordering = ['order']

    def __str__(self):
        return f'{self.order}. {self.name} ({self.approver_group.name})'


class CertificateRequest(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending Review'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_REJECTED, 'Rejected'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='certificate_requests'
    )
    cohort = models.ForeignKey(
        'cohorts.Cohort', on_delete=models.CASCADE, related_name='certificate_requests'
    )
    project_url = models.URLField(help_text='Link to the project/proof of work (e.g. GitHub repo).')
    demo_url = models.URLField(blank=True, help_text='Optional: deployed demo / video link.')
    linkedin_url = models.URLField(blank=True, help_text='Optional: LinkedIn profile.')
    # Cached/derived from CertificateStageDecision rows — never set directly by an admin
    # action, only by certificates.services.record_stage_decision().
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    rejection_reason = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    # Set once every active ApprovalStage has an approved decision — this, not a single
    # reviewer timestamp, is what starts the post-approval cooldown clock.
    fully_approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'certificate_requests'
        ordering = ['-submitted_at']

    def __str__(self):
        return f'{self.user.email} — {self.cohort.name} ({self.status})'


class CertificateStageDecision(models.Model):
    DECISION_APPROVED = 'approved'
    DECISION_REJECTED = 'rejected'
    DECISION_CHOICES = [
        (DECISION_APPROVED, 'Approved'),
        (DECISION_REJECTED, 'Rejected'),
    ]

    request = models.ForeignKey(CertificateRequest, on_delete=models.CASCADE, related_name='stage_decisions')
    stage = models.ForeignKey(ApprovalStage, on_delete=models.PROTECT, related_name='decisions')
    decision = models.CharField(max_length=20, choices=DECISION_CHOICES)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='certificate_stage_decisions'
    )
    decided_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = 'certificate_stage_decisions'
        unique_together = ('request', 'stage')
        ordering = ['stage__order']

    def __str__(self):
        return f'{self.stage.name} — {self.decision} on request #{self.request_id}'


class Certificate(models.Model):
    request = models.OneToOneField(CertificateRequest, on_delete=models.CASCADE, related_name='certificate')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='certificates')
    cohort = models.ForeignKey('cohorts.Cohort', on_delete=models.CASCADE, related_name='certificates')
    certificate_number = models.CharField(max_length=50, unique=True)
    verification_id = models.UUIDField(default=uuid.uuid4, unique=True, db_index=True)
    issued_at = models.DateTimeField(auto_now_add=True)
    revoked = models.BooleanField(default=False)
    revoked_at = models.DateTimeField(null=True, blank=True)
    revoked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='revoked_certificates',
    )
    revoke_reason = models.TextField(blank=True)

    class Meta:
        db_table = 'certificates'
        ordering = ['-issued_at']

    def __str__(self):
        return f'{self.certificate_number} — {self.user.email}'


class CertificateProgressNudge(models.Model):
    """Bookkeeping for the one-time halfway-completion nudge email.
    Deliberately its own table rather than a field on enrollments.Enrollment."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='certificate_nudges')
    cohort = models.ForeignKey('cohorts.Cohort', on_delete=models.CASCADE, related_name='certificate_nudges')
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'certificate_progress_nudges'
        unique_together = ('user', 'cohort')
