import threading
import unittest
import uuid

import pytest
from django.contrib.auth import get_user_model
from django.db import connection, connections
from django.test import TransactionTestCase, override_settings
from django.urls import reverse
from hypothesis import settings as hypothesis_settings
from hypothesis import strategies as st
from hypothesis.extra.django import TestCase as HypothesisDjangoTestCase
from hypothesis.stateful import RuleBasedStateMachine, initialize, invariant, rule
from rest_framework.test import APIClient

from devices.models import Device, DeviceTransferRequest
from devices.models import RefreshToken as DeviceRefreshToken
from devices.models import hash_token
from devices.views import (
    check_device_for_login,
    issue_tokens_for_device,
    make_transfer_ticket,
    rotate_refresh_token,
)

User = get_user_model()

DEVICE_A = str(uuid.UUID('11111111-1111-1111-1111-111111111111'))
DEVICE_B = str(uuid.UUID('22222222-2222-2222-2222-222222222222'))
DEVICE_C = str(uuid.UUID('33333333-3333-3333-3333-333333333333'))


class FakeRequest:
    """Minimal stand-in for DRF Request used by audit/refresh helpers."""

    def __init__(self, data=None):
        self.data = data or {}
        self.META = {'HTTP_USER_AGENT': 'pytest-agent', 'REMOTE_ADDR': '127.0.0.1'}


class DeviceBindingStateMachine(RuleBasedStateMachine):
    """Property-based state machine covering device binding and token rotation."""

    def __init__(self):
        super().__init__()
        self.user = None
        self.active_device_uuid = None
        self.latest_refresh_token = None
        self.revoked_refresh_tokens = []

    @initialize()
    def setup_user(self):
        email = f'sm-{uuid.uuid4().hex[:10]}@example.com'
        self.user = User.objects.create_user(
            username=email, email=email, password='hunter22'
        )
        self.active_device_uuid = None
        self.latest_refresh_token = None
        self.revoked_refresh_tokens = []

    @rule(device_uuid=st.sampled_from([DEVICE_A, DEVICE_B, DEVICE_C]))
    def login(self, device_uuid):
        device, error = check_device_for_login(
            self.user, device_uuid, 'fp-1', 'pytest-agent', 'MacIntel', FakeRequest()
        )
        if self.active_device_uuid is None:
            assert error is None
            assert device is not None
            assert str(device.device_uuid) == device_uuid
            self.active_device_uuid = device_uuid
        elif device_uuid == self.active_device_uuid:
            assert error is None
            assert device is not None
            assert str(device.device_uuid) == device_uuid
        else:
            assert device is None
            assert error is not None
            assert error.status_code == 403
            assert error.data['code'] == 'DEVICE_MISMATCH'
            assert 'transfer_ticket' in error.data

    @rule()
    def issue_token(self):
        if self.active_device_uuid is None:
            return
        active = Device.get_active_device(self.user)
        assert active is not None
        _access, raw_refresh, _expires = issue_tokens_for_device(self.user, active)
        self.latest_refresh_token = raw_refresh

    @rule()
    def rotate_latest_token(self):
        if self.latest_refresh_token is None:
            return
        token_row = DeviceRefreshToken.objects.get(
            token_hash=hash_token(self.latest_refresh_token)
        )
        outcome, _access, new_raw = rotate_refresh_token(token_row, FakeRequest())
        if token_row.device_id and Device.objects.get(pk=token_row.device_id).status != 'active':
            assert outcome in ('device_inactive', 'reuse_detected')
            return
        assert outcome == 'ok'
        self.revoked_refresh_tokens.append(self.latest_refresh_token)
        self.latest_refresh_token = new_raw

    @rule()
    def replay_revoked_token(self):
        if not self.revoked_refresh_tokens:
            return
        old_raw = self.revoked_refresh_tokens.pop(0)
        token_row = DeviceRefreshToken.objects.get(token_hash=hash_token(old_raw))
        outcome, access, new_raw = rotate_refresh_token(token_row, FakeRequest())
        assert outcome == 'reuse_detected'
        assert access is None
        assert new_raw is None
        self.active_device_uuid = None
        self.latest_refresh_token = None
        self.revoked_refresh_tokens.clear()

    @invariant()
    def at_most_one_active_device(self):
        if self.user is None:
            return
        active_count = Device.objects.filter(user=self.user, status='active').count()
        assert active_count <= 1
        if self.active_device_uuid is not None:
            active = Device.get_active_device(self.user)
            assert active is not None
            assert str(active.device_uuid) == self.active_device_uuid


class DeviceBindingPropertyTests(HypothesisDjangoTestCase):
    @override_settings(DEVICE_BINDING_SHADOW_MODE=False)
    def test_device_binding_state_machine(self):
        DeviceBindingStateMachine.TestCase.settings = hypothesis_settings(
            max_examples=25,
            stateful_step_count=15,
            deadline=None,
        )
        DeviceBindingStateMachine.TestCase('runTest').runTest()


@override_settings(DEVICE_BINDING_SHADOW_MODE=False)
@unittest.skipUnless(
    connection.vendor == 'postgresql',
    'Threaded concurrency tests require PostgreSQL row-level locking.',
)
class DeviceBindingPostgresConcurrencyTests(TransactionTestCase):
    """Threaded race-condition tests against PostgreSQL."""

    def setUp(self):
        self.email = f'race-{uuid.uuid4().hex[:8]}@example.com'
        self.user = User.objects.create_user(
            username=self.email, email=self.email, password='hunter22'
        )

    def _run_concurrently(self, fn, count=2):
        barrier = threading.Barrier(count)
        results = []
        errors = []
        lock = threading.Lock()

        def worker(idx):
            connections.close_all()
            try:
                barrier.wait()
                res = fn(idx)
                with lock:
                    results.append(res)
            except Exception as exc:
                with lock:
                    errors.append(exc)
            finally:
                connections.close_all()

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(count)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        return results, errors

    def test_concurrent_first_login_registers_single_active_device(self):
        uuids = [DEVICE_A, DEVICE_B]

        def attempt(idx):
            device, error = check_device_for_login(
                self.user, uuids[idx], f'fp-{idx}', 'agent', 'MacIntel', FakeRequest()
            )
            return device is not None, error.status_code if error else None

        _results, errors = self._run_concurrently(attempt, count=2)
        self.assertEqual(errors, [])
        self.assertEqual(
            Device.objects.filter(user=self.user, status='active').count(), 1
        )

    def test_concurrent_refresh_rotation_allows_at_most_one_success(self):
        device, _ = check_device_for_login(
            self.user, DEVICE_A, 'fp', 'agent', 'MacIntel', FakeRequest()
        )
        _access, raw_refresh, _exp = issue_tokens_for_device(self.user, device)

        def attempt(_idx):
            token_row = DeviceRefreshToken.objects.get(
                token_hash=hash_token(raw_refresh)
            )
            outcome, _acc, _new = rotate_refresh_token(token_row, FakeRequest())
            return outcome

        results, errors = self._run_concurrently(attempt, count=2)
        self.assertEqual(errors, [])
        self.assertEqual(results.count('ok'), 1)

    def test_concurrent_transfer_submissions_create_one_pending_request(self):
        device, _ = check_device_for_login(
            self.user, DEVICE_A, 'fp', 'agent', 'MacIntel', FakeRequest()
        )
        ticket = make_transfer_ticket(self.user, device)

        def attempt(idx):
            client = APIClient()
            resp = client.post(
                reverse('submit-transfer-request'),
                {
                    'transfer_ticket': ticket,
                    'reason': f'new laptop {idx}',
                    'device_uuid': DEVICE_B,
                    'fingerprint_hash': 'fp-b',
                },
                format='json',
            )
            return resp.status_code

        results, errors = self._run_concurrently(attempt, count=2)
        self.assertEqual(errors, [])
        self.assertEqual(results.count(201), 1)
        self.assertEqual(
            DeviceTransferRequest.objects.filter(
                user=self.user, status='pending'
            ).count(),
            1,
        )


@pytest.mark.skip(
    reason=(
        'Deferred: no Razorpay SDK or payment verification endpoint exists on main yet '
        '(enrollments are currently created directly with amount=0, status="active").'
    )
)
def test_razorpay_double_verify_contract():
    pass
