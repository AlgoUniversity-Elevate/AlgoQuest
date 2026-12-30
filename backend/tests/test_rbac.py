# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from datetime import date

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.test import RequestFactory
from rest_framework.test import APITestCase

from batches.models import Batch
from cohorts.admin import PricingPlanInline
from cohorts.models import Cohort, PricingPlan
from curriculum.models import Lesson, LessonPost, LessonReply, Module
from enrollments.models import Enrollment
from security.models import SecurityEvent
from users import rbac
from users.models import CohortRoleAssignment

User = get_user_model()


def _create_cohort(slug, name):
    return Cohort.objects.create(
        name=name, slug=slug, description=f"{name} description", color="from-cyan-500 to-blue-500",
        image="https://example.com/cohort.png", duration="8 weeks", level="Intermediate",
        start_date="2026-03-01", price=1000, original_price=2000, is_active=True,
    )


def _create_user(email, first_name, is_staff=False, is_superuser=False):
    return User.objects.create_user(
        username=email, email=email, password="Password123!",
        first_name=first_name, is_staff=is_staff, is_superuser=is_superuser,
    )


class RBACBaseTestCase(APITestCase):
    def setUp(self):
        rbac.sync_rbac_groups()
        self.factory = RequestFactory()
        self.cohort_a = _create_cohort("cohort-a", "Cohort A")
        self.cohort_b = _create_cohort("cohort-b", "Cohort B")
        self.plan_a = PricingPlan.objects.create(cohort=self.cohort_a, plan_id="upfront", name="Upfront", price=1000, total=1180, description="Full access")
        self.plan_b = PricingPlan.objects.create(cohort=self.cohort_b, plan_id="upfront", name="Upfront B", price=1500, total=1770, description="Full access B")
        self.batch_a1 = Batch.objects.create(cohort=self.cohort_a, name="Batch A1", start_date=date(2026, 3, 1))
        self.batch_a2 = Batch.objects.create(cohort=self.cohort_a, name="Batch A2", start_date=date(2026, 4, 1))
        self.batch_b1 = Batch.objects.create(cohort=self.cohort_b, name="Batch B1", start_date=date(2026, 3, 1))
        self.module_a = Module.objects.create(cohort=self.cohort_a, title="Module A1", order=1, is_published=True)
        self.lesson_a = Lesson.objects.create(module=self.module_a, title="Lesson A1", order=1, is_published=True)
        self.module_b = Module.objects.create(cohort=self.cohort_b, title="Module B1", order=1, is_published=True)
        self.lesson_b = Lesson.objects.create(module=self.module_b, title="Lesson B1", order=1, is_published=True)
        self.student = _create_user("student@example.com", "Student")
        self.other_student = _create_user("student2@example.com", "Other Student")
        self.ta_a = _create_user("ta-a@example.com", "TA A", is_staff=True)
        self.instructor_a = _create_user("instructor-a@example.com", "Instructor A", is_staff=True)
        self.batch_instructor = _create_user("batch-inst@example.com", "Batch Instructor", is_staff=True)
        self.admin_user = _create_user("admin@example.com", "Admin", is_staff=True, is_superuser=True)
        CohortRoleAssignment.objects.create(user=self.ta_a, cohort=self.cohort_a, role=CohortRoleAssignment.ROLE_TA, assigned_by=self.admin_user)
        CohortRoleAssignment.objects.create(user=self.instructor_a, cohort=self.cohort_a, role=CohortRoleAssignment.ROLE_INSTRUCTOR, assigned_by=self.admin_user)
        CohortRoleAssignment.objects.create(user=self.batch_instructor, cohort=self.cohort_a, batch=self.batch_a1, role=CohortRoleAssignment.ROLE_INSTRUCTOR, assigned_by=self.admin_user)
        Enrollment.objects.create(user=self.student, cohort=self.cohort_a, amount=1000, status="active")
        Enrollment.objects.create(user=self.other_student, cohort=self.cohort_b, amount=1500, status="active")
        self.post_a = LessonPost.objects.create(user=self.student, lesson=self.lesson_a, content="Question in cohort A")
        self.reply_a = LessonReply.objects.create(user=self.student, post=self.post_a, content="Reply in cohort A")
        self.post_b = LessonPost.objects.create(user=self.other_student, lesson=self.lesson_b, content="Question in cohort B")
        self.reply_b = LessonReply.objects.create(user=self.other_student, post=self.post_b, content="Reply in cohort B")


class RBACModelAndHelperTests(RBACBaseTestCase):
    def test_groups_and_permissions_synced(self):
        self.assertTrue(Group.objects.filter(name=rbac.GROUP_STUDENT).exists())
        self.assertTrue(Group.objects.filter(name=rbac.GROUP_ADMIN).exists())
        ta_perms = set(Group.objects.get(name=rbac.GROUP_TA).permissions.values_list("codename", flat=True))
        inst_perms = set(Group.objects.get(name=rbac.GROUP_INSTRUCTOR).permissions.values_list("codename", flat=True))
        self.assertIn("delete_lessonpost", ta_perms)
        self.assertIn("delete_lessonreply", ta_perms)
        self.assertIn("view_cohort", ta_perms)
        self.assertNotIn("change_pricingplan", ta_perms)
        self.assertNotIn("change_cohort", ta_perms)
        self.assertNotIn("add_batchenrollment", ta_perms)
        self.assertIn("change_module", inst_perms)
        self.assertIn("add_batchenrollment", inst_perms)
        self.assertNotIn("change_pricingplan", inst_perms)
        self.assertNotIn("change_cohort", inst_perms)

    def test_signal_syncs_user_groups_on_create_and_delete(self):
        self.assertTrue(self.ta_a.groups.filter(name=rbac.GROUP_TA).exists())
        self.assertTrue(self.instructor_a.groups.filter(name=rbac.GROUP_INSTRUCTOR).exists())
        CohortRoleAssignment.objects.filter(user=self.ta_a).delete()
        self.assertFalse(self.ta_a.groups.filter(name=rbac.GROUP_TA).exists())

    def test_batch_must_belong_to_cohort(self):
        with self.assertRaises(ValidationError):
            CohortRoleAssignment.objects.create(user=self.student, cohort=self.cohort_a, batch=self.batch_b1, role=CohortRoleAssignment.ROLE_TA)

    def test_role_resolution_and_capability_helpers(self):
        self.assertEqual(rbac.get_user_role(self.student, self.cohort_a), rbac.ROLE_STUDENT)
        self.assertEqual(rbac.get_user_role(self.ta_a, self.cohort_a), rbac.ROLE_TA)
        self.assertEqual(rbac.get_user_role(self.ta_a, self.cohort_b), rbac.ROLE_STUDENT)
        self.assertEqual(rbac.get_user_role(self.instructor_a, self.cohort_a), rbac.ROLE_INSTRUCTOR)
        self.assertEqual(rbac.get_user_role(self.admin_user, self.cohort_b), rbac.ROLE_ADMIN)
        self.assertFalse(rbac.is_platform_admin(self.ta_a))
        self.assertFalse(rbac.is_platform_admin(self.instructor_a))
        self.assertTrue(rbac.is_platform_admin(self.admin_user))
        self.assertFalse(rbac.can_edit_pricing(self.student))
        self.assertFalse(rbac.can_edit_pricing(self.ta_a))
        self.assertFalse(rbac.can_edit_pricing(self.instructor_a))
        self.assertTrue(rbac.can_edit_pricing(self.admin_user))
        self.assertTrue(rbac.can_moderate_cohort_discussions(self.ta_a, self.cohort_a))
        self.assertFalse(rbac.can_moderate_cohort_discussions(self.ta_a, self.cohort_b))
        self.assertFalse(rbac.can_manage_cohort_curriculum(self.ta_a, self.cohort_a))
        self.assertTrue(rbac.can_manage_cohort_curriculum(self.instructor_a, self.cohort_a))
        self.assertFalse(rbac.can_manage_cohort_curriculum(self.instructor_a, self.cohort_b))
        self.assertTrue(rbac.can_view_batch(self.ta_a, self.batch_a1))
        self.assertFalse(rbac.can_manage_batch(self.ta_a, self.batch_a1))
        self.assertTrue(rbac.can_manage_batch(self.batch_instructor, self.batch_a1))
        self.assertFalse(rbac.can_manage_batch(self.batch_instructor, self.batch_a2))
        self.assertFalse(rbac.can_manage_batch(self.batch_instructor, self.batch_b1))

    def test_legacy_staff_compatibility(self):
        legacy_staff = _create_user("legacy-staff@example.com", "Legacy", is_staff=True)
        self.assertTrue(rbac.is_platform_admin(legacy_staff))
        self.assertFalse(rbac.is_platform_admin(User(email="unsaved@example.com", is_staff=False, is_active=True)))


class RBACDjangoAdminScopingTests(RBACBaseTestCase):
    def _request(self, user):
        req = self.factory.get("/admin/")
        req.user = user
        return req

    def test_ta_admin_scoping_and_pricing_blocked(self):
        req = self._request(self.ta_a)
        cohort_admin = admin.site._registry[Cohort]
        self.assertEqual(list(cohort_admin.get_queryset(req)), [self.cohort_a])
        self.assertTrue(cohort_admin.has_view_permission(req, self.cohort_a))
        self.assertFalse(cohort_admin.has_view_permission(req, self.cohort_b))
        self.assertFalse(cohort_admin.has_change_permission(req, self.cohort_a))
        pricing_admin = admin.site._registry[PricingPlan]
        self.assertFalse(pricing_admin.has_module_permission(req))
        self.assertFalse(pricing_admin.has_view_permission(req, self.plan_a))
        self.assertFalse(pricing_admin.has_add_permission(req))
        self.assertFalse(pricing_admin.has_change_permission(req, self.plan_a))
        self.assertFalse(pricing_admin.has_delete_permission(req, self.plan_a))
        inline = PricingPlanInline(Cohort, admin.site)
        self.assertFalse(inline.has_add_permission(req, self.cohort_a))
        self.assertFalse(inline.has_change_permission(req, self.cohort_a))
        self.assertFalse(inline.has_delete_permission(req, self.cohort_a))
        post_admin = admin.site._registry[LessonPost]
        self.assertEqual(list(post_admin.get_queryset(req)), [self.post_a])
        self.assertTrue(post_admin.has_change_permission(req, self.post_a))
        self.assertTrue(post_admin.has_delete_permission(req, self.post_a))
        self.assertFalse(post_admin.has_change_permission(req, self.post_b))
        self.assertFalse(post_admin.has_delete_permission(req, self.post_b))
        reply_admin = admin.site._registry[LessonReply]
        self.assertEqual(list(reply_admin.get_queryset(req)), [self.reply_a])
        self.assertTrue(reply_admin.has_delete_permission(req, self.reply_a))
        self.assertFalse(reply_admin.has_delete_permission(req, self.reply_b))
        self.assertFalse(admin.site._registry[SecurityEvent].has_view_permission(req))
        self.assertFalse(admin.site._registry[User].has_view_permission(req))

    def test_instructor_admin_scoping_and_pricing_blocked(self):
        req = self._request(self.instructor_a)
        module_admin = admin.site._registry[Module]
        self.assertEqual(list(module_admin.get_queryset(req)), [self.module_a])
        self.assertTrue(module_admin.has_change_permission(req, self.module_a))
        self.assertFalse(module_admin.has_change_permission(req, self.module_b))
        batch_admin = admin.site._registry[Batch]
        self.assertEqual(set(batch_admin.get_queryset(req).values_list("id", flat=True)), {self.batch_a1.id, self.batch_a2.id})
        batch_inst_req = self._request(self.batch_instructor)
        self.assertEqual(list(batch_admin.get_queryset(batch_inst_req)), [self.batch_a1])
        self.assertFalse(admin.site._registry[PricingPlan].has_change_permission(req, self.plan_a))
        self.assertFalse(admin.site._registry[Cohort].has_change_permission(req, self.cohort_a))

    def test_admin_has_full_access_including_pricing(self):
        req = self._request(self.admin_user)
        cohort_admin = admin.site._registry[Cohort]
        self.assertEqual(set(cohort_admin.get_queryset(req).values_list("id", flat=True)), {self.cohort_a.id, self.cohort_b.id})
        self.assertTrue(cohort_admin.has_change_permission(req, self.cohort_a))
        pricing_admin = admin.site._registry[PricingPlan]
        self.assertTrue(pricing_admin.has_module_permission(req))
        self.assertTrue(pricing_admin.has_change_permission(req, self.plan_a))
        self.assertTrue(pricing_admin.has_delete_permission(req, self.plan_b))
