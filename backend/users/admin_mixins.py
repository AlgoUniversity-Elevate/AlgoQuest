# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from users.rbac import (
    ROLE_INSTRUCTOR,
    ROLE_TA,
    get_assigned_batch_ids,
    get_assigned_cohort_ids,
    is_platform_admin,
)


class PlatformAdminOnlyMixin:
    def has_module_permission(self, request):
        return is_platform_admin(request.user)

    def has_view_permission(self, request, obj=None):
        return is_platform_admin(request.user)

    def has_add_permission(self, request):
        return is_platform_admin(request.user)

    def has_change_permission(self, request, obj=None):
        return is_platform_admin(request.user)

    def has_delete_permission(self, request, obj=None):
        return is_platform_admin(request.user)


class CohortScopedAdminMixin:
    cohort_lookup = None
    batch_lookup = None
    allowed_roles = (ROLE_TA, ROLE_INSTRUCTOR)

    def _scoped_queryset(self, request, qs):
        if is_platform_admin(request.user):
            return qs
        if self.batch_lookup:
            batch_ids = get_assigned_batch_ids(request.user, roles=self.allowed_roles)
            if not batch_ids:
                return qs.none()
            return qs.filter(**{f"{self.batch_lookup}__in": batch_ids}).distinct()
        if self.cohort_lookup:
            cohort_ids = get_assigned_cohort_ids(request.user, roles=self.allowed_roles)
            if not cohort_ids:
                return qs.none()
            return qs.filter(**{f"{self.cohort_lookup}__in": cohort_ids}).distinct()
        return qs.none()

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return self._scoped_queryset(request, qs)

    def _object_in_scope(self, request, obj):
        if obj is None or is_platform_admin(request.user):
            return True
        return self._scoped_queryset(
            request, self.model._default_manager.filter(pk=obj.pk)
        ).exists()

    def has_view_permission(self, request, obj=None):
        if not super().has_view_permission(request, obj=obj):
            return False
        return self._object_in_scope(request, obj)

    def has_change_permission(self, request, obj=None):
        if not super().has_change_permission(request, obj=obj):
            return False
        return self._object_in_scope(request, obj)

    def has_delete_permission(self, request, obj=None):
        if not super().has_delete_permission(request, obj=obj):
            return False
        return self._object_in_scope(request, obj)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if not is_platform_admin(request.user):
            cohort_ids = get_assigned_cohort_ids(request.user, roles=self.allowed_roles)
            batch_ids = get_assigned_batch_ids(request.user, roles=self.allowed_roles)
            if db_field.name == "cohort":
                kwargs["queryset"] = db_field.related_model.objects.filter(
                    id__in=cohort_ids
                )
            elif db_field.name == "batch":
                kwargs["queryset"] = db_field.related_model.objects.filter(
                    id__in=batch_ids
                )
            elif db_field.name == "module":
                kwargs["queryset"] = db_field.related_model.objects.filter(
                    cohort_id__in=cohort_ids
                )
            elif db_field.name == "lesson":
                kwargs["queryset"] = db_field.related_model.objects.filter(
                    module__cohort_id__in=cohort_ids
                )
            elif db_field.name == "knowledge_base":
                kwargs["queryset"] = db_field.related_model.objects.filter(
                    cohort_id__in=cohort_ids
                )
            elif db_field.name == "section":
                kwargs["queryset"] = db_field.related_model.objects.filter(
                    knowledge_base__cohort_id__in=cohort_ids
                )
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
