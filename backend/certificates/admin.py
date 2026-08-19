from django.contrib import admin, messages
from django.utils import timezone

from .models import ApprovalStage, Certificate, CertificateProgressNudge, CertificateRequest, CertificateStageDecision
from .services import get_next_actionable_stage, record_stage_decision


class CertificateStageDecisionInline(admin.TabularInline):
    """Read-only decision history — who approved/rejected which stage and when."""
    model = CertificateStageDecision
    extra = 0
    fields = ['stage', 'decision', 'decided_by', 'decided_at', 'notes']
    readonly_fields = fields
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


def approve_current_stage(modeladmin, request, queryset):
    approved, skipped = 0, 0
    for cert_request in queryset:
        stage = get_next_actionable_stage(cert_request)
        if stage is None:
            skipped += 1
            continue
        try:
            record_stage_decision(cert_request, stage, CertificateStageDecision.DECISION_APPROVED, request.user)
            approved += 1
        except ValueError as e:
            skipped += 1
            modeladmin.message_user(request, f'Request #{cert_request.id}: {e}', level=messages.WARNING)
    modeladmin.message_user(request, f'Approved current stage on {approved} request(s), skipped {skipped}.')

approve_current_stage.short_description = "Approve this request's current stage"


def reject_current_stage(modeladmin, request, queryset):
    rejected, skipped = 0, 0
    for cert_request in queryset:
        stage = get_next_actionable_stage(cert_request)
        if stage is None:
            skipped += 1
            continue
        try:
            record_stage_decision(
                cert_request, stage, CertificateStageDecision.DECISION_REJECTED, request.user,
                notes=f'Rejected at "{stage.name}" via admin bulk action by {request.user.email}.',
            )
            rejected += 1
        except ValueError as e:
            skipped += 1
            modeladmin.message_user(request, f'Request #{cert_request.id}: {e}', level=messages.WARNING)
    modeladmin.message_user(request, f'Rejected {rejected} request(s), skipped {skipped}.')

reject_current_stage.short_description = "Reject this request's current stage"


def revoke_certificates(modeladmin, request, queryset):
    updated = queryset.filter(revoked=False).update(
        revoked=True, revoked_at=timezone.now(), revoked_by=request.user
    )
    modeladmin.message_user(request, f'{updated} certificate(s) revoked.')

revoke_certificates.short_description = 'Revoke selected certificates'


@admin.register(ApprovalStage)
class ApprovalStageAdmin(admin.ModelAdmin):
    """The config surface Bhavesh asked for — add/reorder/retire approval stages
    here, no code change needed."""
    list_display = ['order', 'name', 'approver_group', 'is_active']
    list_editable = ['is_active']
    ordering = ['order']


@admin.register(CertificateRequest)
class CertificateRequestAdmin(admin.ModelAdmin):
    list_display = ['user', 'cohort', 'status', 'current_stage', 'submitted_at']
    list_filter = ['status', 'cohort', 'submitted_at']
    search_fields = ['user__email', 'project_url']
    readonly_fields = ['user', 'cohort', 'status', 'submitted_at', 'fully_approved_at']
    actions = [approve_current_stage, reject_current_stage]
    inlines = [CertificateStageDecisionInline]
    fieldsets = (
        ('Request Info', {
            'fields': ('user', 'cohort', 'status', 'rejection_reason', 'submitted_at', 'fully_approved_at'),
        }),
        ('Proof of Work', {
            'fields': ('project_url', 'demo_url', 'linkedin_url'),
        }),
    )

    def current_stage(self, obj):
        if obj.status != CertificateRequest.STATUS_PENDING:
            return '—'
        stage = get_next_actionable_stage(obj)
        return stage.name if stage else '—'
    current_stage.short_description = 'Awaiting'


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = ['certificate_number', 'user', 'cohort', 'issued_at', 'revoked']
    list_filter = ['revoked', 'cohort']
    search_fields = ['certificate_number', 'user__email']
    readonly_fields = ['request', 'user', 'cohort', 'certificate_number', 'verification_id', 'issued_at']
    actions = [revoke_certificates]


@admin.register(CertificateProgressNudge)
class CertificateProgressNudgeAdmin(admin.ModelAdmin):
    list_display = ['user', 'cohort', 'sent_at']
    list_filter = ['cohort']
    search_fields = ['user__email']
