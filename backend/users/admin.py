# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from import_export import resources
from import_export.admin import ImportExportMixin
from .models import User, LoginAttempt, LoginOTP, PasswordResetOTP, CohortRoleAssignment
from .admin_mixins import PlatformAdminOnlyMixin


class UserResource(resources.ModelResource):
    class Meta:
        model = User
        fields = ('id', 'email', 'first_name', 'last_name', 'phone', 'is_active',
                  'is_staff', 'is_superuser', 'date_joined', 'last_login')
        export_order = fields


@admin.register(User)
class UserAdmin(PlatformAdminOnlyMixin, ImportExportMixin, BaseUserAdmin):
    resource_class = UserResource
    list_display = ['email', 'first_name', 'phone', 'is_staff', 'date_joined']
    list_filter = ['is_staff', 'is_superuser', 'is_active']
    search_fields = ['email', 'first_name', 'phone']
    ordering = ['-date_joined']

    fieldsets = BaseUserAdmin.fieldsets + (
        ('Additional Info', {'fields': ('phone', 'avatar')}),
    )


@admin.register(LoginAttempt)
class LoginAttemptAdmin(PlatformAdminOnlyMixin, admin.ModelAdmin):
    list_display = ('email', 'attempts', 'last_attempt_at', 'locked_until', 'account_locked')
    list_filter = ('locked_until',)
    search_fields = ('email',)
    readonly_fields = ('email', 'attempts', 'last_attempt_at', 'locked_until')
    actions = ('unlock_accounts',)
    ordering = ('-last_attempt_at',)

    @admin.display(boolean=True, description='Locked?')
    def account_locked(self, obj):
        return obj.is_locked()

    @admin.action(description='Unlock selected accounts (reset attempts & lockout)')
    def unlock_accounts(self, request, queryset):
        count = queryset.count()
        for record in queryset:
            record.reset()
        self.message_user(request, f'Unlocked {count} account(s) successfully.')


@admin.register(LoginOTP)
class LoginOTPAdmin(PlatformAdminOnlyMixin, admin.ModelAdmin):
    list_display = ('user', 'created_at', 'expires_at', 'used', 'attempts', 'is_valid_now')
    list_filter = ('used',)
    search_fields = ('user__email',)
    readonly_fields = ('user', 'code_hash', 'created_at', 'expires_at', 'used', 'attempts')
    ordering = ('-created_at',)

    @admin.display(boolean=True, description='Valid now?')
    def is_valid_now(self, obj):
        return obj.is_valid()

    def has_add_permission(self, request):
        return False


@admin.register(PasswordResetOTP)
class PasswordResetOTPAdmin(PlatformAdminOnlyMixin, admin.ModelAdmin):
    list_display = ('user', 'created_at', 'expires_at', 'used', 'attempts', 'has_reset_session', 'reset_session_expires_at')
    list_filter = ('used',)
    search_fields = ('user__email',)
    readonly_fields = ('user', 'code_hash', 'created_at', 'expires_at', 'used', 'attempts', 'reset_session_token', 'reset_session_expires_at')
    ordering = ('-created_at',)

    @admin.display(boolean=True, description='Session issued?')
    def has_reset_session(self, obj):
        return obj.reset_session_token is not None

    def has_add_permission(self, request):
        return False


@admin.register(CohortRoleAssignment)
class CohortRoleAssignmentAdmin(PlatformAdminOnlyMixin, admin.ModelAdmin):
    list_display = ('user', 'cohort', 'batch', 'role', 'assigned_by', 'created_at')
    list_filter = ('role', 'cohort')
    search_fields = ('user__email', 'cohort__name', 'batch__name')
    raw_id_fields = ('user', 'assigned_by')
    ordering = ('-created_at',)

    def save_model(self, request, obj, form, change):
        if not obj.assigned_by_id:
            obj.assigned_by = request.user
        super().save_model(request, obj, form, change)
