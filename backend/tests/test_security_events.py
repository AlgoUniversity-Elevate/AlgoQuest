# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from security.models import SecurityEvent

User = get_user_model()


class SecurityLogEndpointTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="student@example.com",
            email="student@example.com",
            password="TestPassword123!",
        )
        self.url = reverse("log-security-event")

    def test_url_is_the_one_the_frontend_calls(self):
        self.assertEqual(self.url, "/api/security/log")

    def test_logged_event_is_saved_to_the_database(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            self.url,
            {
                "event_type": "tab_hidden",
                "lesson_id": 12,
                "cohort_slug": "ai-engineer",
                "metadata": {"source": "test"},
            },
            format="json",
            HTTP_USER_AGENT="pytest-agent",
            REMOTE_ADDR="203.0.113.5",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data, {"logged": True})
        event = SecurityEvent.objects.get()
        self.assertEqual(event.user, self.user)
        self.assertEqual(event.event_type, "tab_hidden")
        self.assertEqual(event.lesson_id, 12)
        self.assertEqual(event.cohort_slug, "ai-engineer")
        self.assertEqual(event.metadata, {"source": "test"})
        self.assertEqual(event.user_agent, "pytest-agent")
        self.assertEqual(event.ip_address, "203.0.113.5")

    def test_forwarded_for_header_sets_the_ip_address(self):
        self.client.force_authenticate(user=self.user)
        self.client.post(
            self.url,
            {"event_type": "window_blur"},
            format="json",
            HTTP_X_FORWARDED_FOR="198.51.100.7, 10.0.0.1",
        )
        self.assertEqual(SecurityEvent.objects.get().ip_address, "198.51.100.7")

    def test_missing_event_type_is_rejected(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(self.url, {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(SecurityEvent.objects.exists())

    def test_unknown_event_type_is_rejected(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(self.url, {"event_type": "not_a_real_event"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(SecurityEvent.objects.exists())

    def test_unauthenticated_request_is_refused(self):
        response = self.client.post(self.url, {"event_type": "tab_hidden"}, format="json")
        self.assertIn(
            response.status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )
        self.assertFalse(SecurityEvent.objects.exists())

    @override_settings(SECURITY_ADMIN_EMAILS=["admin@example.com"])
    def test_serious_events_notify_admins(self):
        self.client.force_authenticate(user=self.user)
        self.client.post(self.url, {"event_type": "devtools_detected"}, format="json")
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("student@example.com", mail.outbox[0].subject)

    @override_settings(SECURITY_ADMIN_EMAILS=["admin@example.com"])
    def test_minor_events_do_not_notify_admins(self):
        self.client.force_authenticate(user=self.user)
        self.client.post(self.url, {"event_type": "tab_hidden"}, format="json")
        self.assertEqual(len(mail.outbox), 0)


class SecurityEventListTests(APITestCase):
    def setUp(self):
        self.student = User.objects.create_user(
            username="student@example.com",
            email="student@example.com",
            password="TestPassword123!",
        )
        self.admin = User.objects.create_user(
            username="admin@example.com",
            email="admin@example.com",
            password="TestPassword123!",
            is_staff=True,
        )
        SecurityEvent.objects.create(user=self.student, event_type="tab_hidden", cohort_slug="ai-engineer")
        SecurityEvent.objects.create(user=self.student, event_type="window_blur", cohort_slug="system-design")
        self.url = reverse("list-security-events")

    def test_admin_can_list_and_filter_events(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.get(self.url, {"event_type": "tab_hidden"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["events"][0]["event_type"], "tab_hidden")

    def test_student_cannot_list_events(self):
        self.client.force_authenticate(user=self.student)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class SecurityLogHasOneImplementationTests(APITestCase):
    def test_progress_app_no_longer_defines_security_log(self):
        import progress.views

        self.assertFalse(hasattr(progress.views, "security_log"))
