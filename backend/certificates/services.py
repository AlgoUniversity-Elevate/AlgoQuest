import logging
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.db.models import Q
from django.utils import timezone

from batches.models import BatchEnrollment
from curriculum.models import Module
from progress.models import LessonProgress

from .models import ApprovalStage, Certificate, CertificateProgressNudge, CertificateRequest, CertificateStageDecision

logger = logging.getLogger(__name__)

COMPLETION_THRESHOLD_PCT = getattr(settings, 'CERTIFICATE_COMPLETION_THRESHOLD_PCT', 100)


def _modules_for_user(cohort, user):
    """Read-only, deliberately duplicated from progress.views._modules_for_user so this
    app never imports from or has to be wired into backend/progress/views.py."""
    batch_enrollment = BatchEnrollment.objects.filter(
        user=user, batch__cohort=cohort
    ).select_related('batch').first()
    batch = batch_enrollment.batch if batch_enrollment else None

    q = Q(cohort=cohort, is_published=True, batches__isnull=True)
    if batch is not None:
        q |= Q(cohort=cohort, is_published=True, batches=batch)
    return Module.objects.filter(q).distinct().prefetch_related('lessons')


def get_cohort_completion(user, cohort):
    """Read-only completion snapshot for a user/cohort — every Module visible to the
    student must individually clear COMPLETION_THRESHOLD_PCT to be eligible."""
    modules = _modules_for_user(cohort, user)
    completed_lesson_ids = set(
        LessonProgress.objects.filter(user=user, completed=True, lesson__module__cohort=cohort)
        .values_list('lesson_id', flat=True)
    )

    module_stats = []
    all_modules_met_threshold = True
    total_lessons = 0
    total_completed = 0

    for module in modules:
        lessons = [l for l in module.lessons.all() if l.is_published]
        m_total = len(lessons)
        m_completed = sum(1 for l in lessons if l.id in completed_lesson_ids)
        pct = round(m_completed / m_total * 100, 1) if m_total > 0 else 100.0
        total_lessons += m_total
        total_completed += m_completed
        if m_total > 0 and pct < COMPLETION_THRESHOLD_PCT:
            all_modules_met_threshold = False
        module_stats.append({'moduleId': module.id, 'title': module.title, 'percent': pct})

    overall_pct = round(total_completed / total_lessons * 100, 1) if total_lessons > 0 else 0.0
    eligible = total_lessons > 0 and all_modules_met_threshold

    return {
        'overall_percent': overall_pct,
        'eligible': eligible,
        'modules': module_stats,
    }


def check_and_nudge_halfway(user, cohort):
    """Send the one-time 50%-completion nudge email. Returns True if it was sent now."""
    if CertificateProgressNudge.objects.filter(user=user, cohort=cohort).exists():
        return False
    completion = get_cohort_completion(user, cohort)
    if completion['overall_percent'] >= 50:
        CertificateProgressNudge.objects.create(user=user, cohort=cohort)
        send_halfway_nudge(user, cohort)
        return True
    return False


def get_next_actionable_stage(cert_request):
    """The first active stage without a decision yet, or None if every active stage is
    already decided (or one was rejected). Sequential: a stage can't be skipped ahead to."""
    decided_stage_ids = set(
        cert_request.stage_decisions.values_list('stage_id', flat=True)
    )
    for stage in ApprovalStage.objects.filter(is_active=True).order_by('order'):
        if stage.id not in decided_stage_ids:
            return stage
    return None


def user_can_act_on_stage(user, stage):
    return user.is_superuser or user.groups.filter(id=stage.approver_group_id).exists()


def record_stage_decision(cert_request, stage, decision, user, notes=''):
    """Record one stage's decision and recompute the request's overall status.
    Raises ValueError if this stage isn't the next actionable one, or the user isn't
    in its approver group — callers (admin actions) should catch and report these."""
    if cert_request.status != CertificateRequest.STATUS_PENDING:
        raise ValueError('This request has already been fully decided.')
    next_stage = get_next_actionable_stage(cert_request)
    if next_stage is None or next_stage.id != stage.id:
        raise ValueError('This stage is not currently actionable for this request.')
    if not user_can_act_on_stage(user, stage):
        raise ValueError(f'You are not a member of the "{stage.approver_group.name}" group.')

    CertificateStageDecision.objects.update_or_create(
        request=cert_request, stage=stage,
        defaults={'decision': decision, 'decided_by': user, 'notes': notes},
    )

    if decision == CertificateStageDecision.DECISION_REJECTED:
        cert_request.status = CertificateRequest.STATUS_REJECTED
        cert_request.rejection_reason = notes
        cert_request.save(update_fields=['status', 'rejection_reason'])
        send_status_email(cert_request)
        return cert_request

    if get_next_actionable_stage(cert_request) is None:
        cert_request.status = CertificateRequest.STATUS_APPROVED
        cert_request.fully_approved_at = timezone.now()
        cert_request.save(update_fields=['status', 'fully_approved_at'])
        send_status_email(cert_request)

        # If the cooldown window is already satisfied at approval time (e.g. it's
        # configured to 0 for local/dev use), issue right away instead of waiting on
        # the next process_certificates cron tick — same rule the cron uses, just
        # checked immediately so a 0h cooldown genuinely means "instant."
        cooldown = timedelta(hours=settings.CERTIFICATE_APPROVAL_COOLDOWN_HOURS)
        if timezone.now() >= cert_request.fully_approved_at + cooldown:
            issue_certificate(cert_request)

    return cert_request


def generate_certificate_number(cohort):
    now = timezone.now()
    cohort_code = ''.join(c for c in cohort.slug.upper().replace('-', '') if c.isalnum())[:4] or 'GEN'
    date_part = now.strftime('%Y-%m%d')
    seq = Certificate.objects.filter(cohort=cohort, issued_at__year=now.year).count() + 1
    return f'AU-{cohort_code}-{date_part}-{seq:03d}'


def issue_certificate(cert_request):
    """Create the Certificate row for an approved, cooled-down request and email the student."""
    number = generate_certificate_number(cert_request.cohort)
    certificate = Certificate.objects.create(
        request=cert_request,
        user=cert_request.user,
        cohort=cert_request.cohort,
        certificate_number=number,
    )
    send_certificate_ready_email(certificate)
    return certificate


def send_halfway_nudge(user, cohort):
    first_name = user.first_name or user.email.split('@')[0]
    subject = f"You're halfway through {cohort.name} — keep going!"
    body = (
        f"Hi {first_name},\n\n"
        f"You've completed 50% of {cohort.name}. Finish the remaining modules to become "
        f"eligible for your Verified Completion Certificate.\n\nKeep up the momentum!"
    )
    try:
        send_mail(
            subject=subject, message=body, from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email], fail_silently=False,
        )
    except Exception:
        logger.exception('Failed to send halfway nudge email to %s', user.email)


def send_admin_priority_email(cert_request):
    if not settings.CERTIFICATE_ADMIN_EMAILS:
        return
    try:
        send_mail(
            subject=f'[Certificate Request] {cert_request.user.email} — {cert_request.cohort.name}',
            message=(
                f'A new certificate request needs review.\n\n'
                f'Student: {cert_request.user.get_full_name() or cert_request.user.email}\n'
                f'Cohort: {cert_request.cohort.name}\n'
                f'Project link: {cert_request.project_url}\n'
                f'Demo link: {cert_request.demo_url or "-"}\n'
                f'Submitted: {cert_request.submitted_at}\n\n'
                f'Review in Django admin.'
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=settings.CERTIFICATE_ADMIN_EMAILS,
            fail_silently=False,
        )
    except Exception:
        logger.exception('Failed to send certificate admin alert for request %s', cert_request.id)


def send_status_email(cert_request):
    first_name = cert_request.user.first_name or cert_request.user.email.split('@')[0]
    if cert_request.status == CertificateRequest.STATUS_REJECTED:
        subject = f'Your certificate request for {cert_request.cohort.name} needs changes'
        body = (
            f"Hi {first_name},\n\n"
            f"Your certificate request for {cert_request.cohort.name} was not approved.\n\n"
            f"Reason: {cert_request.rejection_reason or 'Not specified'}\n\n"
            f"You're welcome to resubmit once addressed."
        )
    else:
        subject = f'Your certificate request for {cert_request.cohort.name} was approved'
        body = (
            f"Hi {first_name},\n\n"
            f"Your certificate request for {cert_request.cohort.name} has been approved. "
            f"Your certificate will generate automatically within "
            f"{settings.CERTIFICATE_APPROVAL_COOLDOWN_HOURS} hours."
        )
    try:
        send_mail(
            subject=subject, message=body, from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[cert_request.user.email], fail_silently=False,
        )
    except Exception:
        logger.exception('Failed to send status email for request %s', cert_request.id)


def send_certificate_ready_email(certificate):
    first_name = certificate.user.first_name or certificate.user.email.split('@')[0]
    verify_url = f'{settings.FRONTEND_URL}/certificates/{certificate.verification_id}'
    subject = f'Your {certificate.cohort.name} certificate is ready'
    body = (
        f"Hi {first_name},\n\n"
        f"Your Verified Completion Certificate for {certificate.cohort.name} is ready.\n\n"
        f"View & download: {verify_url}\n\nCongratulations!"
    )
    try:
        send_mail(
            subject=subject, message=body, from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[certificate.user.email], fail_silently=False,
        )
    except Exception:
        logger.exception('Failed to send certificate-ready email to %s', certificate.user.email)
