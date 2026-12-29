# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib import admin
from django.utils import timezone

from users.admin_mixins import PlatformAdminOnlyMixin
from .models import Device, DeviceAuditLog, DeviceTransferRequest


@admin.register(Device)
class DeviceAdmin(PlatformAdminOnlyMixin, admin.ModelAdmin):
    list_display = ('user', 'device_uuid', 'status', 'platform', 'first_seen_at', 'last_seen_at')
    list_filter = ('status', 'platform')
    search_fields = ('user__email', 'device_uuid')
    readonly_fields = (
        'user', 'device_uuid', 'fingerprint_hash', 'user_agent', 'platform',
        'first_seen_at', 'last_seen_at',
    )
    actions = ('deactivate_devices',)
    ordering = ('-last_seen_at',)

    def has_add_permission(self, request):
        return False

    @admin.action(description='Deactivate selected device(s) (forces re-registration on next login)')
    def deactivate_devices(self, request, queryset):
        count = queryset.update(status='deactivated')
        self.message_user(request, f'Deactivated {count} device(s).')


@admin.register(DeviceTransferRequest)
class DeviceTransferRequestAdmin(PlatformAdminOnlyMixin, admin.ModelAdmin):
    list_display = ('user', 'status', 'old_device', 'requested_device_uuid', 'created_at', 'reviewed_by')
    list_filter = ('status', 'created_at')
    search_fields = ('user__email', 'requested_device_uuid')
    readonly_fields = (
        'user', 'old_device', 'requested_device_uuid', 'requested_fingerprint_hash',
        'requested_user_agent', 'reason', 'created_at',
    )
    actions = ('approve_requests', 'reject_requests', 'force_approve_bypassing_limit')
    ordering = ('-created_at',)

    def has_add_permission(self, request):
        return False

    def _approve(self, request, queryset):
        approved = 0
        for req in queryset.filter(status='pending'):
            if req.old_device:
                req.old_device.status = 'deactivated'
                req.old_device.save(update_fields=['status'])
            new_device = Device.objects.create(
                user=req.user,
                device_uuid=req.requested_device_uuid,
                fingerprint_hash=req.requested_fingerprint_hash,
                user_agent=req.requested_user_agent,
            )
            req.status = 'approved'
            req.reviewed_by = request.user
            req.reviewed_at = timezone.now()
            req.save(update_fields=['status', 'reviewed_by', 'reviewed_at'])
            DeviceAuditLog.objects.create(
                user=req.user, event_type='transfer_approved', device=new_device,
                metadata={'transfer_request_id': req.id},
            )
            approved += 1
        return approved

    @admin.action(description='Approve selected request(s) — deactivates old device, activates new one')
    def approve_requests(self, request, queryset):
        approved = self._approve(request, queryset)
        self.message_user(request, f'Approved {approved} request(s).')

    @admin.action(description='Reject selected request(s)')
    def reject_requests(self, request, queryset):
        count = 0
        for req in queryset.filter(status='pending'):
            req.status = 'rejected'
            req.reviewed_by = request.user
            req.reviewed_at = timezone.now()
            req.save(update_fields=['status', 'reviewed_by', 'reviewed_at'])
            DeviceAuditLog.objects.create(
                user=req.user, event_type='transfer_rejected', metadata={'transfer_request_id': req.id},
            )
            count += 1
        self.message_user(request, f'Rejected {count} request(s).')

    @admin.action(description='Force-approve (superuser only — bypasses the 2-per-30-days cap)')
    def force_approve_bypassing_limit(self, request, queryset):
        if not request.user.is_superuser:
            self.message_user(request, 'Only superusers can force-approve.', level='error')
            return
        approved = self._approve(request, queryset)
        self.message_user(request, f'Force-approved {approved} request(s).')


@admin.register(DeviceAuditLog)
class DeviceAuditLogAdmin(PlatformAdminOnlyMixin, admin.ModelAdmin):
    list_display = ('user', 'event_type', 'device', 'ip_address', 'created_at')
    list_filter = ('event_type', 'created_at')
    search_fields = ('user__email', 'ip_address')
    readonly_fields = ('user', 'event_type', 'device', 'ip_address', 'user_agent', 'metadata', 'created_at')
    ordering = ('-created_at',)
    date_hierarchy = 'created_at'

    def has_add_permission(self, request):
        return False
