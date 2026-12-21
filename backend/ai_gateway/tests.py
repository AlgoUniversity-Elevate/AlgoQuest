"""Tests for the AI gateway: key pool rotation/cooldown behavior, the
client's retry-on-failure logic (Groq and its NVIDIA NIM fallback), and the
Groq-then-NIM fallback in services.generate_completion."""
from unittest.mock import Mock, patch

from django.test import SimpleTestCase, TestCase, override_settings

from ai_gateway.client import GroqClient, NimClient
from ai_gateway.exceptions import AllKeysExhaustedError, NimRequestError, NoKeysConfiguredError
from ai_gateway.key_pool import GroqKeyPool, NimKeyPool
from ai_gateway.services import generate_completion


class NimKeyPoolTests(SimpleTestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()

    def tearDown(self):
        from django.core.cache import cache
        cache.clear()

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

    def test_cooldown_propagates_across_worker_pool_instances_via_cache(self):
        from ai_gateway.key_pool import key_fingerprint

        worker1 = NimKeyPool(['k1', 'k2'])
        worker2 = NimKeyPool(['k1', 'k2'])

        worker1.mark_failed('k1', cooldown_seconds=120)
        snap = {row['fingerprint']: row for row in worker2.status_snapshot()}
        self.assertTrue(snap[key_fingerprint('k1')]['cooling_down'])
        self.assertFalse(snap[key_fingerprint('k2')]['cooling_down'])
        self.assertEqual(list(worker2.candidates()), ['k2'])

        worker1.mark_success('k1')
        snap_after = {row['fingerprint']: row for row in worker2.status_snapshot()}
        self.assertFalse(snap_after[key_fingerprint('k1')]['cooling_down'])


def _mock_response(status_code=200, json_data=None, text=''):
    resp = Mock()
    resp.status_code = status_code
    resp.ok = 200 <= status_code < 300
    resp.json.return_value = json_data or {}
    resp.text = text
    return resp


class NimClientTests(SimpleTestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()

    def tearDown(self):
        from django.core.cache import cache
        cache.clear()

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


class GroqKeyPoolTests(SimpleTestCase):
    """Groq reuses the exact same KeyPool logic as NIM (see key_pool.py) —
    just enough coverage here to confirm the subclass is wired correctly."""

    def test_rejects_empty_key_list(self):
        with self.assertRaises(NoKeysConfiguredError):
            GroqKeyPool([])

    def test_round_robin_order(self):
        pool = GroqKeyPool(['a', 'b'])
        seen = [next(pool.candidates()) for _ in range(4)]
        self.assertEqual(seen, ['a', 'b', 'a', 'b'])


class GroqClientTests(SimpleTestCase):
    @patch('ai_gateway.client.requests.post')
    def test_successful_call_hits_groq_endpoint(self, mock_post):
        mock_post.return_value = _mock_response(
            200, {"choices": [{"message": {"content": "pong"}}]}
        )
        client = GroqClient(pool=GroqKeyPool(['gsk-a']))
        result = client.chat_completion([{"role": "user", "content": "ping"}])

        self.assertEqual(result["choices"][0]["message"]["content"], "pong")
        called_url = mock_post.call_args[0][0]
        self.assertIn("api.groq.com", called_url)

    @patch('ai_gateway.client.requests.post')
    def test_rotates_and_exhausts_like_nim(self, mock_post):
        mock_post.return_value = _mock_response(429, text='rate limited')
        client = GroqClient(pool=GroqKeyPool(['gsk-a', 'gsk-b']))
        with self.assertRaises(AllKeysExhaustedError):
            client.chat_completion([{"role": "user", "content": "ping"}])
        self.assertEqual(mock_post.call_count, 2)


class GenerateCompletionFallbackTests(SimpleTestCase):
    """generate_completion() tries Groq first and falls back to NIM only if
    Groq fails entirely and NIM is actually configured."""

    def setUp(self):
        from ai_gateway import services
        services._clients.clear()

    @override_settings(NVIDIA_NIM_API_KEYS=['nvapi-fallback'])
    @patch('ai_gateway.services.NimClient')
    @patch('ai_gateway.services.GroqClient')
    def test_falls_back_to_nim_when_groq_exhausted(self, mock_groq_cls, mock_nim_cls):
        mock_groq = Mock()
        mock_groq.chat_completion.side_effect = AllKeysExhaustedError("all groq keys down")
        mock_groq_cls.return_value = mock_groq

        mock_nim = Mock()
        mock_nim.chat_completion.return_value = {
            "choices": [{"message": {"content": "nim reply"}}]
        }
        mock_nim_cls.return_value = mock_nim

        text = generate_completion([{"role": "user", "content": "hi"}])

        self.assertEqual(text, "nim reply")
        mock_groq.chat_completion.assert_called_once()
        mock_nim.chat_completion.assert_called_once()

    @override_settings(NVIDIA_NIM_API_KEYS=[])
    @patch('ai_gateway.services.GroqClient')
    def test_does_not_fall_back_when_nim_unconfigured(self, mock_groq_cls):
        mock_groq = Mock()
        mock_groq.chat_completion.side_effect = AllKeysExhaustedError("all groq keys down")
        mock_groq_cls.return_value = mock_groq

        with self.assertRaises(AllKeysExhaustedError):
            generate_completion([{"role": "user", "content": "hi"}])

    @override_settings(NVIDIA_NIM_API_KEYS=['nvapi-fallback'])
    @patch('ai_gateway.services.NimClient')
    @patch('ai_gateway.services.GroqClient')
    def test_does_not_call_nim_when_groq_succeeds(self, mock_groq_cls, mock_nim_cls):
        mock_groq = Mock()
        mock_groq.chat_completion.return_value = {
            "choices": [{"message": {"content": "groq reply"}}]
        }
        mock_groq_cls.return_value = mock_groq
        mock_nim_cls.return_value = Mock()

        text = generate_completion([{"role": "user", "content": "hi"}])

        self.assertEqual(text, "groq reply")
        mock_nim_cls.return_value.chat_completion.assert_not_called()


class PricingAndDashboardTests(SimpleTestCase):
    def test_estimate_cost_usd_for_known_and_custom_models(self):
        from decimal import Decimal
        from ai_gateway.pricing import estimate_cost_usd

        # openai/gpt-oss-120b: $0.15/1M input, $0.60/1M output
        cost = estimate_cost_usd("groq", "openai/gpt-oss-120b", 1_000_000, 1_000_000)
        self.assertEqual(cost, Decimal("0.750000"))

        with override_settings(AI_MODEL_PRICING={"custom-model": ("1.00", "2.00")}):
            custom_cost = estimate_cost_usd("groq", "custom-model", 500_000, 250_000)
            self.assertEqual(custom_cost, Decimal("1.000000"))


class AdminCostDashboardAndConfigTests(TestCase):

    def setUp(self):
        from django.contrib.auth import get_user_model
        from rest_framework.test import APIClient
        from ai_gateway import key_pool as kp_mod

        kp_mod._groq_pool = None
        kp_mod._nim_pool = None

        User = get_user_model()
        self.student = User.objects.create_user(
            username="student_dash", email="sd@example.com", password="password"
        )
        self.staff = User.objects.create_user(
            username="admin_dash",
            email="ad@example.com",
            password="password",
            is_staff=True,
            is_superuser=True,
        )
        self.api = APIClient()

    def tearDown(self):
        from ai_gateway import key_pool as kp_mod

        kp_mod._groq_pool = None
        kp_mod._nim_pool = None

    @override_settings(GROQ_API_KEYS=["gsk-one", "gsk-two"], NVIDIA_NIM_API_KEYS=["nvapi-one"])
    def test_cost_dashboard_api_and_config_update(self):
        from decimal import Decimal
        from django.urls import reverse
        from ai_gateway.key_pool import key_fingerprint
        from ai_gateway.models import AiRateLimitConfig, AiUsageLog

        fp1 = key_fingerprint("gsk-one")
        AiUsageLog.objects.create(
            user=self.student,
            feature=AiUsageLog.FEATURE_FLASHCARDS,
            status=AiUsageLog.STATUS_SUCCESS,
            cache_hit=False,
            provider="groq",
            model="openai/gpt-oss-120b",
            key_fingerprint=fp1,
            prompt_tokens=1000,
            completion_tokens=500,
            total_tokens=1500,
            estimated_cost_usd=Decimal("0.000450"),
        )
        AiUsageLog.objects.create(
            user=self.student,
            feature=AiUsageLog.FEATURE_FLASHCARDS,
            status=AiUsageLog.STATUS_CACHE_HIT,
            cache_hit=True,
            provider="groq",
        )

        # Non-staff blocked
        self.api.force_authenticate(user=self.student)
        self.assertEqual(self.api.get(reverse("admin-ai-cost-dashboard")).status_code, 403)
        self.assertEqual(self.api.get(reverse("admin-ai-config")).status_code, 403)

        # Staff can inspect dashboard & per-key metrics
        self.api.force_authenticate(user=self.staff)
        res = self.api.get(reverse("admin-ai-cost-dashboard"))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["summary"]["live_calls"], 1)
        self.assertEqual(res.data["summary"]["cache_hits"], 1)
        self.assertEqual(res.data["summary"]["cache_hit_rate_pct"], 50.0)

        key_map = {(k["provider"], k["key_fingerprint"]): k for k in res.data["keys"]}
        self.assertIn(("groq", fp1), key_map)
        self.assertEqual(key_map[("groq", fp1)]["total_tokens"], 1500)
        self.assertIn(("nim", key_fingerprint("nvapi-one")), key_map)

        # Staff can update quota/cooldown config and boolean string values safely
        patch_res = self.api.patch(
            reverse("admin-ai-config"),
            {"daily_user_quota": 42, "lesson_cooldown_seconds": 120, "enforce_limits": "false"},
            format="json",
        )
        self.assertEqual(patch_res.status_code, 200)
        self.assertEqual(AiRateLimitConfig.get_solo().daily_user_quota, 42)
        self.assertEqual(AiRateLimitConfig.get_solo().lesson_cooldown_seconds, 120)
        self.assertFalse(AiRateLimitConfig.get_solo().enforce_limits)

        bad_patch = self.api.patch(
            reverse("admin-ai-config"),
            {"enforce_limits": "not-a-bool"},
            format="json",
        )
        self.assertEqual(bad_patch.status_code, 400)

    @override_settings(GROQ_API_KEYS=["gsk-one"], NVIDIA_NIM_API_KEYS=[])
    def test_django_admin_cost_dashboard_html_renders_for_staff(self):
        from django.test import Client
        from django.urls import reverse

        client = Client()
        url = reverse("admin:ai_gateway_cost_dashboard")

        # Anonymous redirected to login
        self.assertEqual(client.get(url).status_code, 302)

        client.force_login(self.staff)
        res = client.get(url)
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Key Pool Usage")
        self.assertContains(res, "Edit Quota")

    @override_settings(GROQ_API_KEYS=[], NVIDIA_NIM_API_KEYS=[])
    def test_empty_zero_usage_dashboard_renders_cleanly(self):
        from django.test import Client
        from django.urls import reverse

        self.api.force_authenticate(user=self.staff)
        api_res = self.api.get(reverse("admin-ai-cost-dashboard"))
        self.assertEqual(api_res.status_code, 200)
        self.assertEqual(api_res.data["summary"]["total_requests"], 0)
        self.assertEqual(api_res.data["summary"]["cache_hit_rate_pct"], 0.0)
        self.assertEqual(api_res.data["keys"], [])

        client = Client()
        client.force_login(self.staff)
        html_res = client.get(reverse("admin:ai_gateway_cost_dashboard"))
        self.assertEqual(html_res.status_code, 200)
        self.assertContains(html_res, "No API keys configured or logged yet.")

    @override_settings(
        GROQ_API_KEYS=["gsk-healthy", "gsk-cooling"],
        NVIDIA_NIM_API_KEYS=["nvapi-backup"],
    )
    def test_multi_key_multi_provider_dashboard_with_cooldown_status(self):
        from decimal import Decimal
        from django.test import Client
        from django.urls import reverse
        from ai_gateway import key_pool as kp_mod
        from ai_gateway.models import AiUsageLog

        # Reset pool singletons so override_settings keys are loaded and mark one key cooling down
        kp_mod._groq_pool = None
        kp_mod._nim_pool = None
        try:
            groq_pool = kp_mod.get_groq_pool()
            groq_pool.mark_failed("gsk-cooling", cooldown_seconds=120)

            AiUsageLog.objects.create(
                user=self.student,
                feature=AiUsageLog.FEATURE_FLASHCARDS,
                status=AiUsageLog.STATUS_SUCCESS,
                cache_hit=False,
                provider="groq",
                model="openai/gpt-oss-120b",
                key_fingerprint=kp_mod.key_fingerprint("gsk-healthy"),
                total_tokens=1000,
                estimated_cost_usd=Decimal("0.000300"),
            )
            AiUsageLog.objects.create(
                user=self.student,
                feature=AiUsageLog.FEATURE_QUIZ,
                status=AiUsageLog.STATUS_SUCCESS,
                cache_hit=False,
                provider="nim",
                model="meta/llama-3.1-70b-instruct",
                key_fingerprint=kp_mod.key_fingerprint("nvapi-backup"),
                total_tokens=2000,
                estimated_cost_usd=Decimal("0.001200"),
            )

            self.api.force_authenticate(user=self.staff)
            res = self.api.get(reverse("admin-ai-cost-dashboard"))
            self.assertEqual(res.status_code, 200)
            key_map = {(k["provider"], k["key_fingerprint"]): k for k in res.data["keys"]}
            self.assertFalse(key_map[("groq", kp_mod.key_fingerprint("gsk-healthy"))]["cooling_down"])
            self.assertTrue(key_map[("groq", kp_mod.key_fingerprint("gsk-cooling"))]["cooling_down"])
            self.assertEqual(len(res.data["providers"]), 2)

            client = Client()
            client.force_login(self.staff)
            html_res = client.get(reverse("admin:ai_gateway_cost_dashboard"))
            self.assertEqual(html_res.status_code, 200)
            self.assertContains(html_res, "Cooldown (")
            self.assertContains(html_res, "GROQ")
            self.assertContains(html_res, "NIM")
        finally:
            from django.core.cache import cache
            cache.clear()
            kp_mod._groq_pool = None
            kp_mod._nim_pool = None

    def test_admin_config_patch_rejects_malformed_and_overflow_values(self):
        from django.urls import reverse

        self.api.force_authenticate(user=self.staff)
        url = reverse("admin-ai-config")
        invalid_payloads = [
            {"daily_user_quota": True},
            {"daily_user_quota": 3_000_000_000},
            {"lesson_cooldown_seconds": -5},
            {"daily_user_cost_cap_usd": "Infinity"},
            {"daily_user_cost_cap_usd": "NaN"},
            {"daily_user_cost_cap_usd": "99999.9999"},
            {"global_daily_cost_cap_usd": "10000000.0000"},
            {"global_daily_cost_cap_usd": "-1.00"},
        ]
        for payload in invalid_payloads:
            res = self.api.patch(url, payload, format="json")
            self.assertEqual(res.status_code, 400, f"Expected 400 for {payload}")
