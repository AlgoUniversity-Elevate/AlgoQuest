# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient, APITestCase

from showcase.models import ProjectSubmission

from .models import PublicProfile


def make_user(local="asha"):
    User = get_user_model()
    email = f"{local}@example.com"
    try:
        return User.objects.create_user(email=email, password="pw12345!")
    except TypeError:
        return User.objects.create_user(username=local, email=email, password="pw12345!")


class PublicProfileTests(APITestCase):
    def setUp(self):
        self.user = make_user()
        self.client = APIClient()

    def test_private_by_default(self):
        self.client.force_authenticate(self.user)
        res = self.client.get("/api/me/public-profile/")
        self.assertEqual(res.status_code, 200)
        self.assertFalse(res.data["is_public"])
        handle = res.data["handle"]
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(f"/api/public/u/{handle}/").status_code, 404)

    def test_opt_in_makes_profile_visible(self):
        self.client.force_authenticate(self.user)
        handle = self.client.get("/api/me/public-profile/").data["handle"]
        res = self.client.patch("/api/me/public-profile/", {"is_public": True}, format="json")
        self.assertEqual(res.status_code, 200)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(f"/api/public/u/{handle}/").status_code, 200)

    def test_section_privacy_and_no_email(self):
        PublicProfile.objects.create(
            user=self.user, handle="asha", is_public=True, show_badges=True
        )
        res = self.client.get("/api/public/u/asha/")
        self.assertEqual(res.status_code, 200)
        self.assertIn("badges", res.data)
        for hidden in ("streak", "projects", "certificates", "email"):
            self.assertNotIn(hidden, res.data)

    def test_only_approved_projects_are_public(self):
        PublicProfile.objects.create(
            user=self.user, handle="asha", is_public=True, show_projects=True
        )
        common = dict(
            user=self.user,
            name="Asha",
            github_id="asha",
            project_github_url="https://github.com/asha/x",
        )
        ProjectSubmission.objects.create(
            project_title="Approved one", status=ProjectSubmission.STATUS_APPROVED, **common
        )
        ProjectSubmission.objects.create(
            project_title="Pending one", status=ProjectSubmission.STATUS_PENDING, **common
        )
        res = self.client.get("/api/public/u/asha/")
        self.assertEqual([p["title"] for p in res.data["projects"]], ["Approved one"])

    def test_settings_require_login(self):
        self.assertIn(self.client.get("/api/me/public-profile/").status_code, (401, 403))
