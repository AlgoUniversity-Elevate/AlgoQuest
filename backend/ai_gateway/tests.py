"""Tests for the NVIDIA NIM AI gateway: key pool rotation/cooldown
behavior and the client's retry-on-failure logic."""
from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from ai_gateway.client import NimClient
from ai_gateway.exceptions import AllKeysExhaustedError, NimRequestError, NoKeysConfiguredError
from ai_gateway.key_pool import NimKeyPool
from ai_gateway.services import generate_completion


class NimKeyPoolTests(SimpleTestCase):
    def test_rejects_empty_key_list(self):
        with self.assertRaises(NoKeysConfiguredError):
            NimKeyPool([])

    def test_round_robin_order(self):
        pool = NimKeyPool(['a', 'b', 'c'])
        seen = [next(pool.candidates()) for _ in range(6)]
        self.assertEqual(seen, ['a', 'b', 'c', 'a', 'b', 'c'])

    def test_skips_keys_on_cooldown(self):
        pool = NimKeyPool(['a', 'b', 'c'])
        pool.mark_failed('b', cooldown_seconds=60)
        self.assertEqual(list(pool.candidates()), ['a', 'c'])

    def test_recovers_after_mark_success(self):
        pool = NimKeyPool(['a', 'b'])
        pool.mark_failed('a', cooldown_seconds=60)
        pool.mark_success('a')
        self.assertEqual(list(pool.candidates()), ['a', 'b'])

    def test_falls_back_to_least_bad_key_when_all_down(self):
        pool = NimKeyPool(['a', 'b'])
        pool.mark_failed('a', cooldown_seconds=100)
        pool.mark_failed('b', cooldown_seconds=1)
        self.assertEqual(list(pool.candidates()), ['b'])


def _mock_response(status_code=200, json_data=None, text=''):
    resp = Mock()
    resp.status_code = status_code
    resp.ok = 200 <= status_code < 300
    resp.json.return_value = json_data or {}
    resp.text = text
    return resp


class NimClientTests(SimpleTestCase):
    def _client(self, keys=('key-a', 'key-b')):
        return NimClient(pool=NimKeyPool(list(keys)))

    @patch('ai_gateway.client.requests.post')
    def test_successful_call_returns_response_json(self, mock_post):
        mock_post.return_value = _mock_response(
            200, {"choices": [{"message": {"content": "pong"}}]}
        )
        result = self._client().chat_completion([{"role": "user", "content": "ping"}])
        self.assertEqual(result["choices"][0]["message"]["content"], "pong")
        self.assertEqual(mock_post.call_count, 1)

    @patch('ai_gateway.client.requests.post')
    def test_rotates_to_next_key_on_rate_limit(self, mock_post):
        mock_post.side_effect = [
            _mock_response(429, text='rate limited'),
            _mock_response(200, {"choices": [{"message": {"content": "pong"}}]}),
        ]
        result, fingerprint = self._client().chat_completion_with_key(
            [{"role": "user", "content": "ping"}]
        )
        self.assertEqual(result["choices"][0]["message"]["content"], "pong")
        self.assertEqual(mock_post.call_count, 2)
        self.assertTrue(fingerprint)

    @patch('ai_gateway.client.requests.post')
    def test_raises_when_all_keys_exhausted(self, mock_post):
        mock_post.return_value = _mock_response(429, text='rate limited')
        client = self._client(keys=('key-a', 'key-b'))
        with self.assertRaises(AllKeysExhaustedError):
            client.chat_completion([{"role": "user", "content": "ping"}])
        self.assertEqual(mock_post.call_count, 2)

    @patch('ai_gateway.client.requests.post')
    def test_bad_request_does_not_rotate_keys(self, mock_post):
        mock_post.return_value = _mock_response(400, text='bad request')
        client = self._client()
        with self.assertRaises(NimRequestError):
            client.chat_completion([{"role": "user", "content": "ping"}])
        self.assertEqual(mock_post.call_count, 1)

    @patch('ai_gateway.client.requests.post')
    def test_auth_failure_cools_key_down_longer_than_rate_limit(self, mock_post):
        mock_post.return_value = _mock_response(401, text='unauthorized')
        pool = NimKeyPool(['key-a', 'key-b'])
        with self.assertRaises(AllKeysExhaustedError):
            NimClient(pool=pool).chat_completion([{"role": "user", "content": "ping"}])
        # Both keys should now be cooling down for the (longer) auth-failure window.
        self.assertEqual(list(pool.candidates()), ['key-a'])  # least-bad fallback only


class ServicesTests(SimpleTestCase):
    @patch('ai_gateway.services._get_client')
    def test_generate_completion_extracts_reply_text(self, mock_get_client):
        mock_client = Mock()
        mock_client.chat_completion.return_value = {
            "choices": [{"message": {"content": "hello"}}]
        }
        mock_get_client.return_value = mock_client

        text = generate_completion([{"role": "user", "content": "hi"}])

        self.assertEqual(text, "hello")
        mock_client.chat_completion.assert_called_once()
