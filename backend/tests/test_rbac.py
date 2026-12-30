# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from rest_framework.test import APITestCase

from batches.models import Batch
from cohorts.models import Cohort
from users import rbac
from users.models import CohortRoleAssignment

User = get_user_model()


class RBACCoreTests(APITestCase):
    def test_groups_signals_and_validation(self):
        rbac.sync_rbac_groups()
        for name in (rbac.GROUP_STUDENT, rbac.GROUP_TA, rbac.GROUP_INSTRUCTOR, rbac.GROUP_ADMIN):
            self.assertTrue(Group.objects.filter(name=name).exists())
        cohort_a = Cohort.objects.create(name="Cohort A", slug="cohort-a", description="A", color="c", image="https://example.com/a.png", duration="8w", level="Int", start_date="2026-03-01", price=1000, original_price=2000)
        cohort_b = Cohort.objects.create(name="Cohort B", slug="cohort-b", description="B", color="c", image="https://example.com/b.png", duration="8w", level="Int", start_date="2026-03-01", price=1000, original_price=2000)
        batch_b = Batch.objects.create(cohort=cohort_b, name="B1", start_date=date(2026, 3, 1))
        ta = User.objects.create_user(username="ta@example.com", email="ta@example.com", password="Password123!", is_staff=True)
        CohortRoleAssignment.objects.create(user=ta, cohort=cohort_a, role=CohortRoleAssignment.ROLE_TA)
        self.assertTrue(ta.groups.filter(name=rbac.GROUP_TA).exists())
        self.assertFalse(rbac.is_platform_admin(ta))
        self.assertFalse(rbac.can_edit_pricing(ta))
        with self.assertRaises(ValidationError):
            CohortRoleAssignment.objects.create(user=ta, cohort=cohort_a, batch=batch_b, role=CohortRoleAssignment.ROLE_TA)
