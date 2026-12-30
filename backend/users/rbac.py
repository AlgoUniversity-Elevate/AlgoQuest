# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib.auth.models import Group, Permission
from django.db.models import Q

ROLE_STUDENT = "student"
ROLE_TA = "ta"
ROLE_INSTRUCTOR = "instructor"
ROLE_ADMIN = "admin"

GROUP_STUDENT = "Student"
GROUP_TA = "TA"
GROUP_INSTRUCTOR = "Instructor"
GROUP_ADMIN = "Admin"

TA_PERMISSIONS = {
    "cohorts": ("view_cohort",),
    "batches": ("view_batch", "view_batchenrollment"),
    "curriculum": (
        "view_module",
        "view_lesson",
        "view_lessonpost",
        "change_lessonpost",
        "delete_lessonpost",
        "view_lessonreply",
        "change_lessonreply",
        "delete_lessonreply",
    ),
    "enrollments": ("view_enrollment",),
    "progress": ("view_lessonprogress", "view_mcqattempt"),
    "showcase": ("view_projectsubmission", "view_projectfeedback", "add_projectfeedback", "change_projectfeedback"),
    "knowledge_base": ("view_knowledgebase", "view_knowledgebasesection", "view_knowledgebasearticle"),
}

INSTRUCTOR_EXTRA_PERMISSIONS = {
    "batches": ("add_batch", "change_batch", "add_batchenrollment", "change_batchenrollment", "delete_batchenrollment"),
    "curriculum": (
        "add_module", "change_module", "delete_module",
        "add_lesson", "change_lesson", "delete_lesson",
        "add_video", "change_video", "delete_video",
        "add_notes", "change_notes", "delete_notes",
        "add_mcq", "change_mcq", "delete_mcq",
        "add_htmlembed", "change_htmlembed", "delete_htmlembed",
    ),
    "showcase": ("change_projectsubmission",),
    "knowledge_base": (
        "add_knowledgebase", "change_knowledgebase",
        "add_knowledgebasesection", "change_knowledgebasesection",
        "add_knowledgebasearticle", "change_knowledgebasearticle",
    ),
}


def _merge_perm_maps(*maps):
    merged = {}
    for perm_map in maps:
        for app_label, codenames in perm_map.items():
            merged.setdefault(app_label, set()).update(codenames)
    return merged


ROLE_GROUP_PERMISSIONS = {
    GROUP_STUDENT: {},
    GROUP_TA: TA_PERMISSIONS,
    GROUP_INSTRUCTOR: _merge_perm_maps(TA_PERMISSIONS, INSTRUCTOR_EXTRA_PERMISSIONS),
}


def _resolve_permissions(perm_map):
    if not perm_map:
        return Permission.objects.none()
    query = Q()
    for app_label, codenames in perm_map.items():
        query |= Q(content_type__app_label=app_label, codename__in=codenames)
    return Permission.objects.filter(query)


def sync_rbac_groups():
    for group_name, perm_map in ROLE_GROUP_PERMISSIONS.items():
        group, _ = Group.objects.get_or_create(name=group_name)
        group.permissions.set(_resolve_permissions(perm_map))
    admin_group, _ = Group.objects.get_or_create(name=GROUP_ADMIN)
    admin_group.permissions.set(Permission.objects.all())


def sync_user_role_groups(user):
    if not user or not user.pk:
        return
    from users.models import CohortRoleAssignment

    roles = set(CohortRoleAssignment.objects.filter(user=user).values_list("role", flat=True))
    ta_group, _ = Group.objects.get_or_create(name=GROUP_TA)
    inst_group, _ = Group.objects.get_or_create(name=GROUP_INSTRUCTOR)
    (user.groups.add if ROLE_TA in roles else user.groups.remove)(ta_group)
    (user.groups.add if ROLE_INSTRUCTOR in roles else user.groups.remove)(inst_group)


def _is_active_authenticated(user):
    return bool(user and user.is_authenticated and user.is_active)


def _to_id(obj):
    return obj.pk if hasattr(obj, "pk") else obj


def is_platform_admin(user):
    if not _is_active_authenticated(user):
        return False
    if user.is_superuser:
        return True
    if user.pk is None:
        return bool(user.is_staff)
    group_names = set(user.groups.values_list("name", flat=True))
    if GROUP_ADMIN in group_names:
        return True
    if GROUP_TA in group_names or GROUP_INSTRUCTOR in group_names:
        return False
    from users.models import CohortRoleAssignment

    if CohortRoleAssignment.objects.filter(user=user).exists():
        return False
    return bool(user.is_staff)


def get_assigned_cohort_ids(user, roles=None):
    if not _is_active_authenticated(user) or user.pk is None:
        return set()
    from users.models import CohortRoleAssignment

    qs = CohortRoleAssignment.objects.filter(user=user)
    if roles is not None:
        qs = qs.filter(role__in=roles)
    return set(qs.values_list("cohort_id", flat=True))


def get_assigned_batch_ids(user, roles=None):
    if not _is_active_authenticated(user) or user.pk is None:
        return set()
    from batches.models import Batch
    from users.models import CohortRoleAssignment

    qs = CohortRoleAssignment.objects.filter(user=user)
    if roles is not None:
        qs = qs.filter(role__in=roles)
    cohort_wide_ids = list(qs.filter(batch__isnull=True).values_list("cohort_id", flat=True))
    batch_ids = set(qs.filter(batch__isnull=False).values_list("batch_id", flat=True))
    if cohort_wide_ids:
        batch_ids.update(Batch.objects.filter(cohort_id__in=cohort_wide_ids).values_list("id", flat=True))
    return batch_ids


def has_cohort_role(user, cohort, roles=(ROLE_TA, ROLE_INSTRUCTOR), batch=None):
    cohort_id = _to_id(cohort)
    if not _is_active_authenticated(user) or user.pk is None or cohort_id is None:
        return False
    from users.models import CohortRoleAssignment

    qs = CohortRoleAssignment.objects.filter(user=user, cohort_id=cohort_id, role__in=roles)
    if batch is not None:
        qs = qs.filter(Q(batch__isnull=True) | Q(batch_id=_to_id(batch)))
    return qs.exists()


def get_user_role(user, cohort=None, batch=None):
    if is_platform_admin(user):
        return ROLE_ADMIN
    if not _is_active_authenticated(user) or user.pk is None:
        return ROLE_STUDENT
    from users.models import CohortRoleAssignment

    qs = CohortRoleAssignment.objects.filter(user=user)
    if cohort is not None:
        qs = qs.filter(cohort_id=_to_id(cohort))
    if batch is not None:
        qs = qs.filter(Q(batch__isnull=True) | Q(batch_id=_to_id(batch)))
    roles = set(qs.values_list("role", flat=True))
    if ROLE_INSTRUCTOR in roles:
        return ROLE_INSTRUCTOR
    if ROLE_TA in roles:
        return ROLE_TA
    return ROLE_STUDENT


def can_moderate_cohort_discussions(user, cohort):
    return is_platform_admin(user) or has_cohort_role(user, cohort, roles=(ROLE_TA, ROLE_INSTRUCTOR))


def can_manage_cohort_curriculum(user, cohort):
    return is_platform_admin(user) or has_cohort_role(user, cohort, roles=(ROLE_INSTRUCTOR,))


def can_view_batch(user, batch):
    if is_platform_admin(user):
        return True
    if not _is_active_authenticated(user) or batch is None:
        return False
    return has_cohort_role(user, batch.cohort_id, roles=(ROLE_TA, ROLE_INSTRUCTOR), batch=batch)


def can_manage_batch(user, batch):
    if is_platform_admin(user):
        return True
    if not _is_active_authenticated(user) or batch is None:
        return False
    return has_cohort_role(user, batch.cohort_id, roles=(ROLE_INSTRUCTOR,), batch=batch)


def can_edit_pricing(user):
    return is_platform_admin(user)


def can_leave_showcase_feedback(user, cohort=None):
    if is_platform_admin(user):
        return True
    if not _is_active_authenticated(user) or user.pk is None:
        return False
    if cohort is not None:
        return has_cohort_role(user, cohort, roles=(ROLE_TA, ROLE_INSTRUCTOR))
    return bool(get_assigned_cohort_ids(user, roles=(ROLE_TA, ROLE_INSTRUCTOR)))
