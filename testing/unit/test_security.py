from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from unittest.mock import patch
from rest_framework.test import APIRequestFactory, force_authenticate

from security.models import SecurityEvent
from security.views import _notify_admins, log_event

User = get_user_model()

class SecurityNotifyAdminsTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="student@example.com",
            email="student@example.com",
            password="pass"
        )
        self.event = SecurityEvent.objects.create(
            user=self.user,
            event_type="screen_share_attempt",
            cohort_slug="test-cohort",
            ip_address="127.0.0.1"
        )

    @override_settings(SECURITY_ADMIN_EMAILS=[])
    @patch("security.views.send_mail")
    def test_notify_admins_disabled_when_empty_emails(self, mock_send_mail):
        """Verifies no email is dispatched if SECURITY_ADMIN_EMAILS list is empty."""
        _notify_admins(self.event)
        mock_send_mail.assert_not_called()

    @override_settings(
        SECURITY_ADMIN_EMAILS=["admin@example.com"], 
        DEFAULT_FROM_EMAIL="alerts@algoquest.com"
    )
    @patch("security.views.send_mail")
    def test_notify_admins_dispatches_email(self, mock_send_mail):
        """Verifies email alert is dispatched with event data when list contains emails."""
        _notify_admins(self.event)
        
        # Verify send_mail was called exactly once
        mock_send_mail.assert_called_once()
        
        # Retrieve keyword arguments sent to send_mail
        args, kwargs = mock_send_mail.call_args
        self.assertIn("[Security Alert]", kwargs["subject"])
        self.assertEqual(kwargs["recipient_list"], ["admin@example.com"])
        self.assertEqual(kwargs["from_email"], "alerts@algoquest.com")
        self.assertIn("student@example.com", kwargs["message"])
        self.assertIn("Screen Share Attempt", kwargs["message"])


class SecurityIPResolutionTestCase(TestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        self.user = User.objects.create_user(
            username="ip-test@example.com",
            email="ip-test@example.com",
            password="pass"
        )

    @patch("security.views._notify_admins")
    def test_log_event_resolves_ip_from_x_forwarded_for(self, mock_notify):
        """Verifies client IP extraction handles proxy chains in HTTP headers."""
        request = self.factory.post(
            "/api/security/log/",
            {"event_type": "window_blur"},
            format="json",
            HTTP_X_FORWARDED_FOR="198.51.100.42, 203.0.113.195, 12.34.56.78"
        )
        # Authenticate the request with our mock user
        force_authenticate(request, user=self.user)
        
        response = log_event(request)
        self.assertEqual(response.status_code, 201)
        
        # Verify the logged IP is the actual first proxy (client IP)
        event = SecurityEvent.objects.first()
        self.assertEqual(event.ip_address, "198.51.100.42")

    @patch("security.views._notify_admins")
    def test_log_event_resolves_ip_from_remote_addr_fallback(self, mock_notify):
        """Verifies client IP extraction falls back to REMOTE_ADDR when proxies are absent."""
        request = self.factory.post(
            "/api/security/log/",
            {"event_type": "window_blur"},
            format="json",
            REMOTE_ADDR="203.0.113.8"
        )
        # Authenticate the request with our mock user
        force_authenticate(request, user=self.user)
        
        response = log_event(request)
        self.assertEqual(response.status_code, 201)
        
        event = SecurityEvent.objects.first()
        self.assertEqual(event.ip_address, "203.0.113.8")
