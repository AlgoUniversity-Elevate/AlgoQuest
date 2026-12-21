import uuid
from datetime import timedelta
from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import RequestFactory
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from devices.models import (
    Device,
    DeviceAuditLog,
    RefreshToken as DeviceRefreshToken,
    generate_opaque_token,
    hash_token,
)
from devices.views import (
    _log_audit,
    check_device_for_login,
    is_exempt_from_device_binding,
    issue_tokens_for_device,
    make_transfer_ticket,
    _unsign_transfer_ticket,
)

User = get_user_model()


class DeviceSecurityModelsAndHelpersTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="device-user@example.com",
            email="device-user@example.com",
            password="TestPassword123!",
        )

    def test_generate_and_hash_opaque_token(self):
        token1 = generate_opaque_token()
        token2 = generate_opaque_token()
        self.assertNotEqual(token1, token2)

        hash1 = hash_token(token1)
        self.assertEqual(len(hash1), 64)
        self.assertEqual(hash1, hash_token(token1))

    def test_device_model_and_active_lookup(self):
        device_uuid = uuid.uuid4()
        device = Device.objects.create(
            user=self.user,
            device_uuid=device_uuid,
            fingerprint_hash="fp123",
            platform="MacIntel",
        )
        self.assertEqual(str(device), f"{self.user.email} — {device_uuid} (active)")
        self.assertEqual(Device.get_active_device(self.user), device)

        # Deactivate device
        device.status = "deactivated"
        device.save()
        self.assertIsNone(Device.get_active_device(self.user))

    def test_refresh_token_validity(self):
        raw_token = generate_opaque_token()
        token_row = DeviceRefreshToken.objects.create(
            user=self.user,
            token_hash=hash_token(raw_token),
            expires_at=timezone.now() + timedelta(days=30),
        )
        self.assertTrue(token_row.is_valid())

        # Revoked token
        token_row.revoked_at = timezone.now()
        token_row.save()
        self.assertFalse(token_row.is_valid())

        # Expired token
        token_row.revoked_at = None
        token_row.expires_at = timezone.now() - timedelta(minutes=1)
        token_row.save()
        self.assertFalse(token_row.is_valid())

    def test_transfer_ticket_sign_and_unsign(self):
        device = Device.objects.create(user=self.user, device_uuid=uuid.uuid4())
        ticket = make_transfer_ticket(self.user, device)
        self.assertIsInstance(ticket, str)

        payload = _unsign_transfer_ticket(ticket)
        self.assertIsNotNone(payload)
        self.assertEqual(payload["user_id"], self.user.id)
        self.assertEqual(payload["old_device_id"], device.id)

        # Corrupted ticket
        self.assertIsNone(_unsign_transfer_ticket("invalid.bad.signature"))

    def test_log_audit_helper(self):
        _log_audit(
            user=self.user,
            event_type="login_success",
            metadata={"browser": "Firefox"},
        )
        log = DeviceAuditLog.objects.filter(user=self.user).first()
        self.assertIsNotNone(log)
        self.assertEqual(log.event_type, "login_success")
        self.assertEqual(log.metadata.get("browser"), "Firefox")


class DeviceBindingAndRefreshViewsTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="binding-user@example.com",
            email="binding-user@example.com",
            password="TestPassword123!",
        )
        self.factory = RequestFactory()

    def test_check_device_for_login_first_device_registers(self):
        req = self.factory.post("/api/auth/login")
        device_uuid = str(uuid.uuid4())
        device, err = check_device_for_login(
            user=self.user,
            device_uuid=device_uuid,
            fingerprint_hash="fp-hash",
            user_agent="TestAgent",
            platform="Windows",
            request=req,
        )
        self.assertIsNone(err)
        self.assertIsNotNone(device)
        self.assertEqual(str(device.device_uuid), device_uuid)

    def test_check_device_missing_uuid_returns_400(self):
        req = self.factory.post("/api/auth/login")
        device, err = check_device_for_login(
            user=self.user,
            device_uuid=None,
            fingerprint_hash="",
            user_agent="",
            platform="",
            request=req,
        )
        self.assertIsNone(device)
        self.assertIsNotNone(err)
        self.assertEqual(err.status_code, status.HTTP_400_BAD_REQUEST)

    def test_staff_exempt_from_device_binding(self):
        self.user.is_staff = True
        self.user.save()
        self.assertTrue(is_exempt_from_device_binding(self.user))
        req = self.factory.post("/api/auth/login")
        device, err = check_device_for_login(
            user=self.user,
            device_uuid=None,
            fingerprint_hash="",
            user_agent="",
            platform="",
            request=req,
        )
        self.assertIsNone(err)
        self.assertIsNone(device)

    def test_refresh_view_missing_cookie(self):
        response = self.client.post(reverse("refresh"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.data.get("code"), "REFRESH_MISSING")

    def test_refresh_view_invalid_cookie(self):
        self.client.cookies[settings.DEVICE_REFRESH_COOKIE_NAME] = "non-existent-refresh-token"
        response = self.client.post(reverse("refresh"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.data.get("code"), "REFRESH_INVALID")

    def test_refresh_view_valid_cookie_rotates_token(self):
        device = Device.objects.create(user=self.user, device_uuid=uuid.uuid4())
        access, raw_refresh, _ = issue_tokens_for_device(self.user, device)

        self.client.cookies[settings.DEVICE_REFRESH_COOKIE_NAME] = raw_refresh
        response = self.client.post(reverse("refresh"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("token", response.data)
