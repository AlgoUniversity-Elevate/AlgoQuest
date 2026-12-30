# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import hashlib
from unittest import mock

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase

from users.serializers import SignupSerializer
from users.validators import BreachedPasswordValidator

PATCH_TARGET = 'users.validators.urllib.request.urlopen'


def _fake_response(body):
    resp = mock.MagicMock()
    resp.read.return_value = body.encode('utf-8')
    resp.__enter__.return_value = resp
    return resp


def _suffix(password):
    return hashlib.sha1(password.encode('utf-8')).hexdigest().upper()[5:]


class BreachedPasswordValidatorTests(SimpleTestCase):
    def test_rejects_breached_password(self):
        body = f"{_suffix('hunter2')}:12345\r\n0000000000000000000000000000000000A:1"
        with mock.patch(PATCH_TARGET, return_value=_fake_response(body)):
            with self.assertRaises(ValidationError) as ctx:
                BreachedPasswordValidator().validate('hunter2')
        self.assertEqual(ctx.exception.code, 'password_breached')

    def test_accepts_password_not_in_breach_list(self):
        body = '0000000000000000000000000000000000A:3'
        with mock.patch(PATCH_TARGET, return_value=_fake_response(body)):
            BreachedPasswordValidator().validate('a-very-unique-passphrase')

    def test_ignores_padding_entries_with_zero_count(self):
        body = f"{_suffix('padded-pass')}:0"
        with mock.patch(PATCH_TARGET, return_value=_fake_response(body)):
            BreachedPasswordValidator().validate('padded-pass')

    def test_fails_open_when_api_unavailable(self):
        with mock.patch(PATCH_TARGET, side_effect=OSError('network down')):
            BreachedPasswordValidator().validate('anything-at-all')

    def test_only_hash_prefix_is_sent(self):
        with mock.patch(PATCH_TARGET, return_value=_fake_response('')) as urlopen:
            BreachedPasswordValidator().validate('hunter2')
        request = urlopen.call_args[0][0]
        full_hash = hashlib.sha1(b'hunter2').hexdigest().upper()
        self.assertTrue(request.full_url.endswith(full_hash[:5]))
        self.assertNotIn(full_hash[5:], request.full_url)


class SignupBreachCheckTests(TestCase):
    def _data(self, password):
        return {'name': 'Test User', 'email': 'new@example.com', 'password': password}

    def test_signup_rejects_breached_password(self):
        body = f"{_suffix('hunter2')}:999"
        with mock.patch(PATCH_TARGET, return_value=_fake_response(body)):
            serializer = SignupSerializer(data=self._data('hunter2'))
            self.assertFalse(serializer.is_valid())
        self.assertIn('password', serializer.errors)