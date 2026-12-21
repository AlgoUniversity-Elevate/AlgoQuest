from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from devices.models import Device, DeviceTransferRequest
from devices.models import RefreshToken as DeviceRefreshToken
from devices.models import generate_opaque_token, hash_token
from devices.views import (
    check_device_for_login,
    issue_tokens_for_device,
    make_transfer_ticket,
    rotate_refresh_token,
)

User = get_user_model()

DEVICE_A = '11111111-1111-1111-1111-111111111111'
DEVICE_B = '22222222-2222-2222-2222-222222222222'


def make_user(email='student@example.com', password='hunter22', **extra):
    return User.objects.create_user(username=email, email=email, password=password, **extra)


class FakeRequest:
    """Minimal stand-in for DRF's Request, enough for the _log_audit/_client_ip helpers."""
    def __init__(self, data=None):
        self.data = data or {}
        self.META = {'HTTP_USER_AGENT': 'pytest-agent', 'REMOTE_ADDR': '127.0.0.1'}


@override_settings(DEVICE_BINDING_SHADOW_MODE=False)
class CheckDeviceForLoginTests(TestCase):
    def test_first_login_registers_device(self):
        user = make_user()
        device, error = check_device_for_login(
            user, DEVICE_A, 'fp-1', 'UA-1', 'MacIntel', FakeRequest()
        )
        self.assertIsNone(error)
        self.assertEqual(str(device.device_uuid), DEVICE_A)
        self.assertEqual(device.status, 'active')

    def test_matching_device_passes_and_updates_last_seen(self):
        user = make_user()
        first, _ = check_device_for_login(user, DEVICE_A, 'fp-1', 'UA-1', 'MacIntel', FakeRequest())
        second, error = check_device_for_login(user, DEVICE_A, 'fp-2', 'UA-1', 'MacIntel', FakeRequest())
        self.assertIsNone(error)
        self.assertEqual(first.id, second.id)
        self.assertEqual(second.fingerprint_hash, 'fp-2')  # drift logged, not blocked

    def test_mismatched_device_blocks_with_ticket(self):
        user = make_user()
        check_device_for_login(user, DEVICE_A, 'fp-1', 'UA-1', 'MacIntel', FakeRequest())
        device, response = check_device_for_login(user, DEVICE_B, 'fp-2', 'UA-2', 'Win32', FakeRequest())
        self.assertIsNone(device)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.data['code'], 'DEVICE_MISMATCH')
        self.assertIn('transfer_ticket', response.data)
        self.assertTrue(response.data['can_submit_transfer_request'])

    def test_pending_request_disables_resubmission_flag(self):
        user = make_user()
        check_device_for_login(user, DEVICE_A, '', '', '', FakeRequest())
        old_device = Device.get_active_device(user)
        DeviceTransferRequest.objects.create(
            user=user, old_device=old_device, requested_device_uuid=DEVICE_B, reason='lost laptop',
        )
        _, response = check_device_for_login(user, DEVICE_B, '', '', '', FakeRequest())
        self.assertFalse(response.data['can_submit_transfer_request'])

    def test_missing_device_uuid_rejected(self):
        user = make_user()
        device, response = check_device_for_login(user, None, '', '', '', FakeRequest())
        self.assertIsNone(device)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data['code'], 'DEVICE_UUID_MISSING')

    def test_staff_exempt_no_device_row_created(self):
        staff = make_user(email='staff@example.com', is_staff=True)
        device, error = check_device_for_login(staff, None, '', '', '', FakeRequest())
        self.assertIsNone(device)
        self.assertIsNone(error)
        self.assertEqual(Device.objects.filter(user=staff).count(), 0)

    @override_settings(DEVICE_BINDING_SHADOW_MODE=True)
    def test_shadow_mode_logs_but_never_blocks(self):
        user = make_user()
        check_device_for_login(user, DEVICE_A, '', '', '', FakeRequest())
        device, error = check_device_for_login(user, DEVICE_B, '', '', '', FakeRequest())
        self.assertIsNone(error)
        self.assertEqual(str(device.device_uuid), DEVICE_A)  # active device unchanged


@override_settings(DEVICE_BINDING_SHADOW_MODE=False)
class RefreshTokenRotationTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.device, _ = check_device_for_login(self.user, DEVICE_A, '', '', '', FakeRequest())

    def test_rotation_issues_new_token_and_revokes_old(self):
        _access, raw_refresh, _exp = issue_tokens_for_device(self.user, self.device)
        token_row = DeviceRefreshToken.objects.get(token_hash=hash_token(raw_refresh))

        outcome, new_access, new_raw_refresh = rotate_refresh_token(token_row, FakeRequest())

        self.assertEqual(outcome, 'ok')
        self.assertIsNotNone(new_access)
        token_row.refresh_from_db()
        self.assertIsNotNone(token_row.revoked_at)
        self.assertIsNotNone(token_row.replaced_by)

    def test_reuse_of_rotated_token_revokes_chain_and_deactivates_device(self):
        _access, raw_refresh, _exp = issue_tokens_for_device(self.user, self.device)
        token_row = DeviceRefreshToken.objects.get(token_hash=hash_token(raw_refresh))
        rotate_refresh_token(token_row, FakeRequest())  # first, legitimate rotation

        token_row.refresh_from_db()
        outcome, new_access, new_raw_refresh = rotate_refresh_token(token_row, FakeRequest())  # replay

        self.assertEqual(outcome, 'reuse_detected')
        self.assertIsNone(new_access)
        self.device.refresh_from_db()
        self.assertEqual(self.device.status, 'deactivated')

    def test_expired_token_rejected(self):
        raw_refresh = generate_opaque_token()
        token_row = DeviceRefreshToken.objects.create(
            user=self.user, device=self.device, token_hash=hash_token(raw_refresh),
            expires_at=timezone.now() - timedelta(days=1),
        )
        outcome, new_access, _ = rotate_refresh_token(token_row, FakeRequest())
        self.assertEqual(outcome, 'expired')
        self.assertIsNone(new_access)

    def test_deactivated_device_rejected(self):
        self.device.status = 'deactivated'
        self.device.save(update_fields=['status'])
        _access, raw_refresh, _exp = issue_tokens_for_device(self.user, self.device)
        token_row = DeviceRefreshToken.objects.get(token_hash=hash_token(raw_refresh))
        outcome, new_access, _ = rotate_refresh_token(token_row, FakeRequest())
        self.assertEqual(outcome, 'device_inactive')
        self.assertIsNone(new_access)

    def test_device_uuid_cross_check_on_refresh(self):
        _access, raw_refresh, _exp = issue_tokens_for_device(self.user, self.device)
        token_row = DeviceRefreshToken.objects.get(token_hash=hash_token(raw_refresh))
        outcome, new_access, _ = rotate_refresh_token(token_row, FakeRequest({'device_uuid': DEVICE_B}))
        self.assertEqual(outcome, 'device_mismatch')
        self.assertIsNone(new_access)

    def test_exempt_user_refresh_has_no_device(self):
        staff = make_user(email='staff2@example.com', is_staff=True)
        _access, raw_refresh, _exp = issue_tokens_for_device(staff, None)
        token_row = DeviceRefreshToken.objects.get(token_hash=hash_token(raw_refresh))
        outcome, new_access, _ = rotate_refresh_token(token_row, FakeRequest())
        self.assertEqual(outcome, 'ok')
        self.assertIsNotNone(new_access)


class TransferTicketTests(TestCase):
    def test_round_trips_and_rejects_tampering(self):
        user = make_user()
        device, _ = check_device_for_login(user, DEVICE_A, '', '', '', FakeRequest())
        ticket = make_transfer_ticket(user, device)
        self.assertIsInstance(ticket, str)

        tampered = ticket[:-1] + ('a' if ticket[-1] != 'a' else 'b')
        from devices.views import _unsign_transfer_ticket
        self.assertIsNone(_unsign_transfer_ticket(tampered))
        payload = _unsign_transfer_ticket(ticket)
        self.assertEqual(payload['user_id'], user.id)
        self.assertEqual(payload['old_device_id'], device.id)

    @override_settings(DEVICE_TRANSFER_TICKET_MAX_AGE_SECONDS=0)
    def test_expired_ticket_rejected(self):
        user = make_user()
        device, _ = check_device_for_login(user, DEVICE_A, '', '', '', FakeRequest())
        ticket = make_transfer_ticket(user, device)
        from devices.views import _unsign_transfer_ticket
        self.assertIsNone(_unsign_transfer_ticket(ticket))


@override_settings(DEVICE_BINDING_SHADOW_MODE=False)
class DeviceBindingEndToEndTests(TestCase):
    """Exercises the real HTTP endpoints in users.urls / devices.urls."""

    def setUp(self):
        self.client = APIClient()
        self.email = 'student@example.com'
        self.password = 'hunter22'
        self.user = make_user(email=self.email, password=self.password)

    def _login(self, device_uuid, fingerprint_hash='fp'):
        return self.client.post(
            reverse('login'),
            {'email': self.email, 'password': self.password,
             'device_uuid': device_uuid, 'fingerprint_hash': fingerprint_hash},
            format='json',
        )

    def test_login_registers_device_on_first_use(self):
        response = self._login(DEVICE_A)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Device.objects.filter(user=self.user, device_uuid=DEVICE_A, status='active').exists())
        self.assertIn('refresh_token', self.client.cookies)

    def test_login_from_second_device_is_blocked(self):
        self._login(DEVICE_A)
        self.client.cookies.clear()
        response = self._login(DEVICE_B)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.data['code'], 'DEVICE_MISMATCH')

    def test_refresh_endpoint_rotates_token(self):
        self._login(DEVICE_A)
        refresh_response = self.client.post(reverse('refresh'), {}, format='json')
        self.assertEqual(refresh_response.status_code, 200)
        self.assertIn('token', refresh_response.data)

    def test_logout_revokes_refresh_token(self):
        response = self._login(DEVICE_A)
        access = response.data['token']
        raw_refresh = self.client.cookies['refresh_token'].value
        token_row = DeviceRefreshToken.objects.get(token_hash=hash_token(raw_refresh))
        self.assertTrue(token_row.is_valid())

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        self.client.post(reverse('logout'), {}, format='json')

        token_row.refresh_from_db()
        self.assertFalse(token_row.is_valid())

    def test_full_transfer_request_and_admin_approval_cycle(self):
        self._login(DEVICE_A)
        self.client.cookies.clear()
        blocked = self._login(DEVICE_B)
        ticket = blocked.data['transfer_ticket']

        submit = self.client.post(
            reverse('submit-transfer-request'),
            {'transfer_ticket': ticket, 'reason': 'new laptop', 'device_uuid': DEVICE_B,
             'fingerprint_hash': 'fp-b'},
            format='json',
        )
        self.assertEqual(submit.status_code, 201)

        request_obj = DeviceTransferRequest.objects.get(user=self.user)
        self.assertEqual(request_obj.status, 'pending')

        # A second submission while one is pending is rejected.
        blocked_again = self._login(DEVICE_B)
        dup = self.client.post(
            reverse('submit-transfer-request'),
            {'transfer_ticket': blocked_again.data['transfer_ticket'], 'reason': 'still new laptop',
             'device_uuid': DEVICE_B},
            format='json',
        )
        self.assertEqual(dup.status_code, 409)
        self.assertEqual(dup.data['code'], 'TRANSFER_PENDING')

        # Approve like the admin action does.
        old_device = request_obj.old_device
        old_device.status = 'deactivated'
        old_device.save(update_fields=['status'])
        Device.objects.create(user=self.user, device_uuid=request_obj.requested_device_uuid)
        request_obj.status = 'approved'
        request_obj.reviewed_at = timezone.now()
        request_obj.save(update_fields=['status', 'reviewed_at'])

        self.client.cookies.clear()
        allowed = self._login(DEVICE_B)
        self.assertEqual(allowed.status_code, 200)

    def test_approved_transfer_cap_enforced(self):
        old_device = Device.objects.create(user=self.user, device_uuid=DEVICE_A, status='deactivated')
        for _ in range(2):
            DeviceTransferRequest.objects.create(
                user=self.user, old_device=old_device, requested_device_uuid=DEVICE_B,
                reason='r', status='approved', reviewed_at=timezone.now(),
            )

        self._login(DEVICE_A)  # registers a fresh active device
        self.client.cookies.clear()
        blocked = self._login(DEVICE_B)
        ticket = blocked.data['transfer_ticket']

        response = self.client.post(
            reverse('submit-transfer-request'),
            {'transfer_ticket': ticket, 'reason': 'one more please', 'device_uuid': DEVICE_B},
            format='json',
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.data['code'], 'TRANSFER_LIMIT_REACHED')
