# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from users.models import CohortRoleAssignment
from users.rbac import sync_user_role_groups


@receiver(post_save, sender=CohortRoleAssignment)
def _sync_groups_on_assignment_save(sender, instance, **kwargs):
    sync_user_role_groups(instance.user)


@receiver(post_delete, sender=CohortRoleAssignment)
def _sync_groups_on_assignment_delete(sender, instance, **kwargs):
    sync_user_role_groups(instance.user)
