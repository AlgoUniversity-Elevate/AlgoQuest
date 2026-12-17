import json
from unittest.mock import patch

from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from cohorts.models import Cohort
from enrollments.models import Enrollment
from curriculum.models import Module, Lesson, Flashcard
from users.models import User
from ai_gateway.exceptions import AiGatewayError

class FlashcardsAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', email='test@example.com', password='password')
        self.cohort = Cohort.objects.create(name="Test Cohort", slug="test-cohort", price=0, original_price=0)
        self.module = Module.objects.create(cohort=self.cohort, title="Test Module", is_published=True)
        self.lesson = Lesson.objects.create(
            module=self.module, 
            title="Test Lesson", 
            description="Test Description",
            is_published=True
        )
        Enrollment.objects.create(user=self.user, cohort=self.cohort, amount=0, status='active')
        self.url = reverse('generate-flashcards', args=[self.lesson.id])
        self.client.force_authenticate(user=self.user)

    @patch('curriculum.views.generate_completion')
    def test_valid_generation(self, mock_generate):
        mock_generate.return_value = json.dumps({
            "flashcards": [
                {"front": "F1", "back": "B1"},
                {"front": "F2", "back": "B2"},
                {"front": "F3", "back": "B3"},
                {"front": "F4", "back": "B4"},
                {"front": "F5", "back": "B5"}
            ]
        })
        
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Flashcard.objects.count(), 5)
        self.assertEqual(len(response.data['flashcards']), 5)
        
    @patch('curriculum.views.generate_completion')
    def test_existing_flashcards_no_ai_call(self, mock_generate):
        Flashcard.objects.create(user=self.user, lesson=self.lesson, front="Existing F", back="Existing B", order=0)
        
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['flashcards']), 1)
        self.assertEqual(response.data['flashcards'][0]['front'], "Existing F")
        mock_generate.assert_not_called()

    @patch('curriculum.views.generate_completion')
    def test_malformed_json(self, mock_generate):
        mock_generate.return_value = "This is not valid JSON"
        
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(Flashcard.objects.count(), 0)

    @patch('curriculum.views.generate_completion')
    def test_invalid_card_count(self, mock_generate):
        mock_generate.return_value = json.dumps({
            "flashcards": [
                {"front": "F1", "back": "B1"}
            ]
        })
        
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(Flashcard.objects.count(), 0)

    @patch('curriculum.views.generate_completion')
    def test_empty_fields(self, mock_generate):
        mock_generate.return_value = json.dumps({
            "flashcards": [
                {"front": "F1", "back": "B1"},
                {"front": "F2", "back": "B2"},
                {"front": "F3", "back": "B3"},
                {"front": "F4", "back": "B4"},
                {"front": "", "back": "B5"}
            ]
        })
        
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(Flashcard.objects.count(), 0)

    @patch('curriculum.views.generate_completion')
    def test_aigateway_error(self, mock_generate):
        mock_generate.side_effect = AiGatewayError("API failed")
        
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(Flashcard.objects.count(), 0)


class AiEndpointsRequireEnrollmentTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='outsider', email='out@example.com', password='password')
        cohort = Cohort.objects.create(name="C", slug="c", price=0, original_price=0)
        module = Module.objects.create(cohort=cohort, title="M", is_published=True)
        self.lesson = Lesson.objects.create(module=module, title="L", is_published=True)
        self.client.force_authenticate(user=self.user)

    @patch('curriculum.views.generate_completion')
    def test_unenrolled_user_gets_403_and_no_ai_call(self, mock_generate):
        for name in ('generate-flashcards', 'generate-quiz', 'evaluate-quiz'):
            res = self.client.post(reverse(name, args=[self.lesson.id]), {'answers': []}, format='json')
            self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN, name)
        mock_generate.assert_not_called()


class AiRateLimitCacheAndAnalyticsTests(APITestCase):
    def setUp(self):
        from ai_gateway.models import AiRateLimitConfig
        from ai_gateway import key_pool as kp_mod
        from ai_gateway import services

        services._clients.clear()
        kp_mod._groq_pool = None
        kp_mod._nim_pool = None
        self.user = User.objects.create_user(username='student1', email='s1@example.com', password='password')
        self.user2 = User.objects.create_user(username='student2', email='s2@example.com', password='password')
        self.cohort = Cohort.objects.create(name='AI Cohort', slug='ai-cohort', price=0, original_price=0)
        self.module = Module.objects.create(cohort=self.cohort, title='M1', is_published=True)
        self.lesson1 = Lesson.objects.create(
            module=self.module, title='Lesson 1', description='Content 1', order=1, is_published=True
        )
        self.lesson2 = Lesson.objects.create(
            module=self.module, title='Lesson 2', description='Content 2', order=2, is_published=True
        )
        self.lesson3 = Lesson.objects.create(
            module=self.module, title='Lesson 3', description='Content 3', order=3, is_published=True
        )
        Enrollment.objects.create(user=self.user, cohort=self.cohort, amount=0, status='active')
        Enrollment.objects.create(user=self.user2, cohort=self.cohort, amount=0, status='active')

        self.config = AiRateLimitConfig.get_solo()
        self.config.daily_user_quota = 5
        self.config.lesson_cooldown_seconds = 300
        self.config.cache_ttl_hours = 168
        self.config.enforce_limits = True
        self.config.save()

    def tearDown(self):
        from ai_gateway import key_pool as kp_mod
        from ai_gateway import services

        services._clients.clear()
        kp_mod._groq_pool = None
        kp_mod._nim_pool = None

    @staticmethod
    def _flashcards_payload():
        return json.dumps({
            'flashcards': [
                {'front': f'F{i}', 'back': f'- Point A\n- Point B\n- Point C {i}'}
                for i in range(1, 6)
            ]
        })

    @staticmethod
    def _quiz_payload():
        return json.dumps({
            'questions': [
                {
                    'question': f'Question {i}',
                    'question_type': 'mcq',
                    'options': ['A', 'B', 'C', 'D'],
                    'correct_answer': 0,
                    'explanation': 'Because A.',
                }
                for i in range(1, 6)
            ]
        })

    @override_settings(POSTHOG_ENABLED=True, GROQ_API_KEYS=['gsk-test-key-1'], NVIDIA_NIM_API_KEYS=[])
    @patch('analytics.client.posthog.capture')
    @patch('ai_gateway.client.requests.post')
    def test_first_request_succeeds_and_emits_posthog_with_cost(self, mock_post, mock_capture):
        from unittest.mock import Mock
        from ai_gateway.models import AiLessonCache, AiUsageLog

        resp = Mock()
        resp.status_code = 200
        resp.ok = True
        resp.json.return_value = {
            'model': 'openai/gpt-oss-120b',
            'choices': [{'message': {'content': self._quiz_payload()}}],
            'usage': {'prompt_tokens': 1000, 'completion_tokens': 500, 'total_tokens': 1500},
        }
        mock_post.return_value = resp

        self.client.force_authenticate(user=self.user)
        res = self.client.post(reverse('generate-quiz', args=[self.lesson1.id]))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertFalse(res.data['cached'])
        self.assertEqual(res['X-AI-Cache'], 'MISS')
        self.assertEqual(len(res.data['questions']), 5)

        log = AiUsageLog.objects.get(user=self.user, lesson=self.lesson1, feature='quiz')
        self.assertEqual(log.status, AiUsageLog.STATUS_SUCCESS)
        self.assertEqual(log.provider, 'groq')
        self.assertEqual(log.total_tokens, 1500)
        self.assertGreater(float(log.estimated_cost_usd), 0.0)
        self.assertTrue(log.key_fingerprint)

        self.assertTrue(
            AiLessonCache.objects.filter(lesson=self.lesson1, feature='quiz').exists()
        )

        mock_capture.assert_called_once()
        event_name = mock_capture.call_args[0][0]
        props = mock_capture.call_args[1]['properties']
        self.assertEqual(event_name, 'ai_quiz_generated')
        self.assertEqual(props['provider'], 'groq')
        self.assertEqual(props['total_tokens'], 1500)
        self.assertFalse(props['cache_hit'])
        self.assertGreater(props['estimated_cost_usd'], 0.0)

    @override_settings(POSTHOG_ENABLED=True)
    @patch('analytics.client.posthog.capture')
    @patch('curriculum.views.generate_completion')
    def test_repeat_request_across_users_hits_shared_cache(self, mock_generate, mock_capture):
        from ai_gateway.models import AiLessonCache, AiUsageLog

        mock_generate.return_value = self._flashcards_payload()

        self.client.force_authenticate(user=self.user)
        res1 = self.client.post(reverse('generate-flashcards', args=[self.lesson1.id]))
        self.assertEqual(res1.status_code, status.HTTP_200_OK)
        self.assertFalse(res1.data['cached'])
        self.assertEqual(mock_generate.call_count, 1)

        # Second enrolled user requests the same lesson -> hits shared AiLessonCache
        self.client.force_authenticate(user=self.user2)
        res2 = self.client.post(reverse('generate-flashcards', args=[self.lesson1.id]))
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertTrue(res2.data['cached'])
        self.assertEqual(res2['X-AI-Cache'], 'HIT')
        self.assertEqual(len(res2.data['flashcards']), 5)
        self.assertEqual(mock_generate.call_count, 1)

        cache_entry = AiLessonCache.objects.get(lesson=self.lesson1, feature='flashcards')
        self.assertEqual(cache_entry.hit_count, 1)
        self.assertTrue(
            AiUsageLog.objects.filter(
                user=self.user2, lesson=self.lesson1, status=AiUsageLog.STATUS_CACHE_HIT, cache_hit=True
            ).exists()
        )
        last_props = mock_capture.call_args[1]['properties']
        self.assertTrue(last_props['cache_hit'])
        self.assertEqual(last_props['estimated_cost_usd'], 0.0)

    @override_settings(POSTHOG_ENABLED=True)
    @patch('analytics.client.posthog.capture')
    @patch('curriculum.views.generate_completion')
    def test_forced_repeat_triggers_per_lesson_cooldown_429(self, mock_generate, mock_capture):
        mock_generate.return_value = self._flashcards_payload()
        self.client.force_authenticate(user=self.user)
        url = reverse('generate-flashcards', args=[self.lesson1.id])

        res1 = self.client.post(url)
        self.assertEqual(res1.status_code, status.HTTP_200_OK)

        res2 = self.client.post(url, {'force': True}, format='json')
        self.assertEqual(res2.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(res2.data['code'], 'lesson_cooldown')
        self.assertIn('Retry-After', res2)
        self.assertIn('reset_at', res2.data)
        self.assertIn('available at', res2.data['error'])
        self.assertEqual(mock_generate.call_count, 1)

        event_names = [call[0][0] for call in mock_capture.call_args_list]
        self.assertIn('ai_rate_limited', event_names)

    @override_settings(POSTHOG_ENABLED=True)
    @patch('analytics.client.posthog.capture')
    @patch('curriculum.views.generate_completion')
    def test_daily_quota_exceeded_returns_429_with_reset_time(self, mock_generate, mock_capture):
        self.config.daily_user_quota = 2
        self.config.lesson_cooldown_seconds = 0
        self.config.save()

        mock_generate.return_value = self._flashcards_payload()
        self.client.force_authenticate(user=self.user)

        self.assertEqual(
            self.client.post(reverse('generate-flashcards', args=[self.lesson1.id])).status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            self.client.post(reverse('generate-flashcards', args=[self.lesson2.id])).status_code,
            status.HTTP_200_OK,
        )

        res3 = self.client.post(reverse('generate-flashcards', args=[self.lesson3.id]))
        self.assertEqual(res3.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(res3.data['code'], 'daily_quota_exceeded')
        self.assertEqual(res3.data['limit'], 2)
        self.assertEqual(res3.data['used'], 2)
        self.assertGreater(res3.data['retry_after_seconds'], 0)
        self.assertIn('reset_at', res3.data)
        self.assertIn('resets at', res3.data['error'])
        self.assertIn('Retry-After', res3)
        self.assertEqual(mock_generate.call_count, 2)

        last_event = mock_capture.call_args_list[-1]
        self.assertEqual(last_event[0][0], 'ai_rate_limited')
        self.assertEqual(last_event[1]['properties']['reason'], 'daily_quota_exceeded')

    @patch('curriculum.views.generate_completion')
    def test_daily_user_cost_cap_returns_429(self, mock_generate):
        from decimal import Decimal
        from ai_gateway.models import AiUsageLog

        self.config.daily_user_quota = 50
        self.config.lesson_cooldown_seconds = 0
        self.config.daily_user_cost_cap_usd = Decimal('0.0100')
        self.config.save()

        AiUsageLog.objects.create(
            user=self.user,
            lesson=self.lesson1,
            feature='flashcards',
            status=AiUsageLog.STATUS_SUCCESS,
            cache_hit=False,
            provider='groq',
            estimated_cost_usd=Decimal('0.010000'),
        )

        self.client.force_authenticate(user=self.user)
        res = self.client.post(reverse('generate-quiz', args=[self.lesson2.id]))
        self.assertEqual(res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(res.data['code'], 'daily_cost_cap_exceeded')
        mock_generate.assert_not_called()

    @patch('curriculum.views.generate_completion')
    def test_exact_daily_quota_boundary_midday_bump_and_429_no_double_count(self, mock_generate):
        self.config.daily_user_quota = 20
        self.config.lesson_cooldown_seconds = 0
        self.config.save()

        mock_generate.return_value = self._flashcards_payload()
        self.client.force_authenticate(user=self.user)
        url = reverse('generate-flashcards', args=[self.lesson1.id])

        # Requests 1..20 succeed
        for _ in range(20):
            res = self.client.post(url, {'force': True}, format='json')
            self.assertEqual(res.status_code, status.HTTP_200_OK)

        # Request 21 (and repeated blocked retries) return 429 and do not inflate quota
        for _ in range(3):
            blocked = self.client.post(url, {'force': True}, format='json')
            self.assertEqual(blocked.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
            self.assertEqual(blocked.data['used'], 20)
            self.assertEqual(blocked.data['limit'], 20)

        # Admin bumps limit mid-day from 20 -> 25; requests 21..25 succeed, 26 returns 429
        self.config.daily_user_quota = 25
        self.config.save()

        for _ in range(5):
            res = self.client.post(url, {'force': True}, format='json')
            self.assertEqual(res.status_code, status.HTTP_200_OK)

        res26 = self.client.post(url, {'force': True}, format='json')
        self.assertEqual(res26.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(res26.data['used'], 25)
        self.assertEqual(mock_generate.call_count, 25)

    @patch('curriculum.views.generate_completion')
    def test_reset_time_accuracy_and_midnight_rollover(self, mock_generate):
        from datetime import datetime
        from zoneinfo import ZoneInfo

        self.config.daily_user_quota = 1
        self.config.lesson_cooldown_seconds = 0
        self.config.save()
        mock_generate.return_value = self._flashcards_payload()
        self.client.force_authenticate(user=self.user)

        ist = ZoneInfo('Asia/Kolkata')
        before_midnight = datetime(2026, 12, 17, 23, 55, 0, tzinfo=ist)
        after_midnight = datetime(2026, 12, 18, 0, 0, 1, tzinfo=ist)

        with patch('ai_gateway.rate_limit.timezone.now', return_value=before_midnight):
            res1 = self.client.post(reverse('generate-flashcards', args=[self.lesson1.id]))
            self.assertEqual(res1.status_code, status.HTTP_200_OK)

            res2 = self.client.post(reverse('generate-flashcards', args=[self.lesson2.id]))
            self.assertEqual(res2.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
            self.assertEqual(res2.data['retry_after_seconds'], 300)
            self.assertEqual(res2.data['reset_at'], '2026-12-18T00:00:00+05:30')
            self.assertIn('5m', res2.data['error'])
            self.assertIn('2026-12-18 00:00 IST', res2.data['error'])

        with patch('ai_gateway.rate_limit.timezone.now', return_value=after_midnight):
            res3 = self.client.post(reverse('generate-flashcards', args=[self.lesson2.id]))
            self.assertEqual(res3.status_code, status.HTTP_200_OK)

    @patch('curriculum.views.generate_completion')
    def test_cache_hits_do_not_consume_daily_quota(self, mock_generate):
        self.config.daily_user_quota = 1
        self.config.lesson_cooldown_seconds = 0
        self.config.save()
        mock_generate.return_value = self._flashcards_payload()

        # User 1 burns 1/1 quota on lesson1, then repeats lesson1 (free cache hits)
        self.client.force_authenticate(user=self.user)
        self.assertEqual(
            self.client.post(reverse('generate-flashcards', args=[self.lesson1.id])).status_code, 200
        )
        for _ in range(3):
            repeat = self.client.post(reverse('generate-flashcards', args=[self.lesson1.id]))
            self.assertEqual(repeat.status_code, 200)
            self.assertTrue(repeat.data['cached'])

        # User 2 hits shared cache on lesson1 (free), then still has 1/1 quota left for lesson2
        self.client.force_authenticate(user=self.user2)
        u2_cached = self.client.post(reverse('generate-flashcards', args=[self.lesson1.id]))
        self.assertEqual(u2_cached.status_code, 200)
        self.assertTrue(u2_cached.data['cached'])

        u2_live = self.client.post(reverse('generate-flashcards', args=[self.lesson2.id]))
        self.assertEqual(u2_live.status_code, 200)
        self.assertFalse(u2_live.data['cached'])
        self.assertEqual(mock_generate.call_count, 2)

    @patch('curriculum.views.generate_completion')
    def test_per_user_isolation_and_unauthenticated_rejection(self, mock_generate):
        from rest_framework.test import APIClient
        from ai_gateway.models import AiUsageLog

        self.config.daily_user_quota = 1
        self.config.lesson_cooldown_seconds = 0
        self.config.save()
        mock_generate.return_value = self._flashcards_payload()

        # Unauthenticated requests fail cleanly with 401 and create no usage logs
        anon = APIClient()
        self.assertEqual(
            anon.post(reverse('generate-flashcards', args=[self.lesson1.id])).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            anon.post(reverse('generate-quiz', args=[self.lesson1.id])).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(AiUsageLog.objects.count(), 0)

        # User 1 exhausts quota; User 2 is unaffected
        self.client.force_authenticate(user=self.user)
        self.assertEqual(
            self.client.post(reverse('generate-flashcards', args=[self.lesson1.id])).status_code, 200
        )
        self.assertEqual(
            self.client.post(reverse('generate-flashcards', args=[self.lesson2.id])).status_code, 429
        )

        self.client.force_authenticate(user=self.user2)
        self.assertEqual(
            self.client.post(reverse('generate-flashcards', args=[self.lesson2.id])).status_code, 200
        )

    @patch('curriculum.views.generate_completion')
    def test_shared_daily_quota_across_flashcards_and_quiz(self, mock_generate):
        self.config.daily_user_quota = 2
        self.config.lesson_cooldown_seconds = 0
        self.config.save()
        self.client.force_authenticate(user=self.user)

        mock_generate.return_value = self._flashcards_payload()
        self.assertEqual(
            self.client.post(reverse('generate-flashcards', args=[self.lesson1.id])).status_code, 200
        )

        mock_generate.return_value = self._quiz_payload()
        self.assertEqual(
            self.client.post(reverse('generate-quiz', args=[self.lesson1.id])).status_code, 200
        )

        # Third live AI request across either endpoint hits combined daily quota (2/2)
        mock_generate.return_value = self._flashcards_payload()
        res3 = self.client.post(reverse('generate-flashcards', args=[self.lesson2.id]))
        self.assertEqual(res3.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(res3.data['code'], 'daily_quota_exceeded')
        self.assertEqual(res3.data['used'], 2)

    @patch('curriculum.views.generate_completion')
    def test_cooldown_window_expiry_and_isolation_across_lessons_and_users(self, mock_generate):
        from datetime import datetime, timedelta
        from zoneinfo import ZoneInfo

        self.config.daily_user_quota = 20
        self.config.lesson_cooldown_seconds = 30
        self.config.save()
        mock_generate.return_value = self._flashcards_payload()

        ist = ZoneInfo('Asia/Kolkata')
        t0 = datetime(2026, 12, 17, 12, 0, 0, tzinfo=ist)
        t_plus_5_4s = t0 + timedelta(seconds=5, milliseconds=400)
        t_plus_30s = t0 + timedelta(seconds=30)

        self.client.force_authenticate(user=self.user)
        with patch('ai_gateway.rate_limit.timezone.now', return_value=t0):
            self.assertEqual(
                self.client.post(reverse('generate-flashcards', args=[self.lesson1.id])).status_code, 200
            )
            # Different lesson immediately succeeds (not blocked by lesson1 cooldown)
            self.assertEqual(
                self.client.post(reverse('generate-flashcards', args=[self.lesson2.id])).status_code, 200
            )

        with patch('ai_gateway.rate_limit.timezone.now', return_value=t_plus_5_4s):
            # Forced retry on lesson1 at +5.4s triggers cooldown (24.6s left -> ceil = 25s)
            cool = self.client.post(
                reverse('generate-flashcards', args=[self.lesson1.id]),
                {'force': True},
                format='json',
            )
            self.assertEqual(cool.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
            self.assertEqual(cool.data['code'], 'lesson_cooldown')
            self.assertEqual(cool.data['retry_after_seconds'], 25)

            # Non-forced retry inside cooldown still serves cached data (200 OK)
            cached = self.client.post(reverse('generate-flashcards', args=[self.lesson1.id]))
            self.assertEqual(cached.status_code, status.HTTP_200_OK)
            self.assertTrue(cached.data['cached'])

            # User 2 is not blocked by User 1's cooldown on lesson1
            self.client.force_authenticate(user=self.user2)
            u2_forced = self.client.post(
                reverse('generate-flashcards', args=[self.lesson1.id]),
                {'force': True},
                format='json',
            )
            self.assertEqual(u2_forced.status_code, status.HTTP_200_OK)

        # Advancing past the 30s cooldown allows User 1's forced retry through
        self.client.force_authenticate(user=self.user)
        with patch('ai_gateway.rate_limit.timezone.now', return_value=t_plus_30s):
            after = self.client.post(
                reverse('generate-flashcards', args=[self.lesson1.id]),
                {'force': True},
                format='json',
            )
            self.assertEqual(after.status_code, status.HTTP_200_OK)
            self.assertFalse(after.data['cached'])

    @patch('curriculum.views.generate_completion')
    def test_quiz_cache_vs_cooldown_order_and_schema_consistency(self, mock_generate):
        self.config.daily_user_quota = 1
        self.config.lesson_cooldown_seconds = 300
        self.config.save()
        mock_generate.return_value = self._quiz_payload()

        self.client.force_authenticate(user=self.user)
        url = reverse('generate-quiz', args=[self.lesson1.id])
        fresh = self.client.post(url)
        self.assertEqual(fresh.status_code, 200)
        self.assertFalse(fresh.data['cached'])
        fresh_keys = set(fresh.data['questions'][0].keys())
        self.assertNotIn('correct_answer', fresh_keys)
        self.assertNotIn('explanation', fresh_keys)

        # User 1 retries without force inside cooldown & at 1/1 quota -> cache hit
        repeat = self.client.post(url)
        self.assertEqual(repeat.status_code, 200)
        self.assertTrue(repeat.data['cached'])
        self.assertEqual(set(repeat.data['questions'][0].keys()), fresh_keys)

        # User 2 requests same lesson -> shared cache hit, identical schema, 0 LLM calls
        self.client.force_authenticate(user=self.user2)
        u2_res = self.client.post(url)
        self.assertEqual(u2_res.status_code, 200)
        self.assertTrue(u2_res.data['cached'])
        self.assertEqual(set(u2_res.data['questions'][0].keys()), fresh_keys)
        self.assertEqual(mock_generate.call_count, 1)

    @patch('curriculum.views.generate_completion')
    def test_content_change_invalidates_cache_and_failures_are_not_cached(self, mock_generate):
        from ai_gateway.models import AiLessonCache

        self.config.lesson_cooldown_seconds = 0
        self.client.force_authenticate(user=self.user)

        # 1. Gateway error (503) and malformed JSON (500) must NOT create a cache entry
        mock_generate.side_effect = AiGatewayError('both providers failed')
        self.assertEqual(
            self.client.post(reverse('generate-flashcards', args=[self.lesson1.id])).status_code,
            status.HTTP_503_SERVICE_UNAVAILABLE,
        )
        self.assertEqual(AiLessonCache.objects.count(), 0)

        mock_generate.side_effect = None
        mock_generate.return_value = 'not json'
        self.assertEqual(
            self.client.post(reverse('generate-flashcards', args=[self.lesson1.id])).status_code,
            status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
        self.assertEqual(AiLessonCache.objects.count(), 0)

        # 2. Valid generation creates cache entry
        mock_generate.return_value = self._flashcards_payload()
        self.assertEqual(
            self.client.post(reverse('generate-flashcards', args=[self.lesson1.id])).status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(AiLessonCache.objects.count(), 1)

        # 3. Changing lesson content invalidates shared cache for User 2
        self.lesson1.description = 'Updated lesson description with new concepts'
        self.lesson1.save(update_fields=['description'])

        self.client.force_authenticate(user=self.user2)
        res = self.client.post(reverse('generate-flashcards', args=[self.lesson1.id]))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertFalse(res.data['cached'])
        self.assertEqual(mock_generate.call_count, 4)

    @override_settings(
        POSTHOG_ENABLED=True,
        GROQ_API_KEYS=['gsk-fail-key'],
        NVIDIA_NIM_API_KEYS=['nvapi-ok-key'],
    )
    @patch('analytics.client.posthog.capture')
    @patch('ai_gateway.client.requests.post')
    def test_provider_fallback_to_nim_records_nim_in_posthog_and_usage_log(self, mock_post, mock_capture):
        from unittest.mock import Mock
        from ai_gateway.models import AiUsageLog

        groq_429 = Mock(status_code=429, ok=False, text='rate limit')
        nim_200 = Mock(status_code=200, ok=True, text='')
        nim_200.json.return_value = {
            'model': 'meta/llama-3.1-70b-instruct',
            'choices': [{'message': {'content': self._flashcards_payload()}}],
            'usage': {'prompt_tokens': 800, 'completion_tokens': 400, 'total_tokens': 1200},
        }
        mock_post.side_effect = [groq_429, nim_200]

        self.client.force_authenticate(user=self.user)
        res = self.client.post(reverse('generate-flashcards', args=[self.lesson1.id]))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data['flashcards']), 5)

        log = AiUsageLog.objects.get(user=self.user, lesson=self.lesson1, feature='flashcards')
        self.assertEqual(log.provider, 'nim')
        self.assertEqual(log.model, 'meta/llama-3.1-70b-instruct')
        self.assertEqual(log.total_tokens, 1200)
        self.assertGreater(float(log.estimated_cost_usd), 0.0)

        props = mock_capture.call_args[1]['properties']
        self.assertEqual(props['provider'], 'nim')
        self.assertEqual(props['total_tokens'], 1200)
        self.assertFalse(props['cache_hit'])

    @override_settings(POSTHOG_ENABLED=True)
    @patch('analytics.client.posthog.capture', side_effect=RuntimeError('PostHog timeout'))
    @patch('curriculum.views.generate_completion')
    def test_posthog_outage_never_breaks_ai_endpoints(self, mock_generate, _mock_capture):
        self.client.force_authenticate(user=self.user)

        mock_generate.return_value = self._flashcards_payload()
        res_fc = self.client.post(reverse('generate-flashcards', args=[self.lesson1.id]))
        self.assertEqual(res_fc.status_code, status.HTTP_200_OK)

        mock_generate.return_value = self._quiz_payload()
        res_qz = self.client.post(reverse('generate-quiz', args=[self.lesson1.id]))
        self.assertEqual(res_qz.status_code, status.HTTP_200_OK)

    @patch('curriculum.views.generate_completion')
    def test_same_user_gets_fresh_flashcards_and_quiz_when_lesson_content_changes(self, mock_generate):
        from curriculum.models import GeneratedQuizQuestion

        self.config.lesson_cooldown_seconds = 0
        self.config.save()
        self.client.force_authenticate(user=self.user)

        # Initial generation for user1
        mock_generate.return_value = self._flashcards_payload()
        res_fc1 = self.client.post(reverse('generate-flashcards', args=[self.lesson1.id]))
        self.assertEqual(res_fc1.status_code, status.HTTP_200_OK)
        self.assertFalse(res_fc1.data['cached'])

        mock_generate.return_value = self._quiz_payload()
        res_qz1 = self.client.post(reverse('generate-quiz', args=[self.lesson1.id]))
        self.assertEqual(res_qz1.status_code, status.HTTP_200_OK)
        self.assertFalse(res_qz1.data['cached'])

        # Instructor updates lesson description -> same user must get refreshed content (no duplicates)
        self.lesson1.description = 'Completely revised syllabus content'
        self.lesson1.save(update_fields=['description'])

        updated_fc = json.dumps({
            'flashcards': [
                {'front': f'NewF{i}', 'back': f'- Updated {i}'} for i in range(1, 6)
            ]
        })
        mock_generate.return_value = updated_fc
        res_fc2 = self.client.post(reverse('generate-flashcards', args=[self.lesson1.id]))
        self.assertEqual(res_fc2.status_code, status.HTTP_200_OK)
        self.assertFalse(res_fc2.data['cached'])
        self.assertEqual(res_fc2.data['flashcards'][0]['front'], 'NewF1')
        self.assertEqual(Flashcard.objects.filter(user=self.user, lesson=self.lesson1).count(), 5)

        updated_qz = json.dumps({
            'questions': [
                {
                    'question': f'Updated Q{i}',
                    'question_type': 'mcq',
                    'options': ['A', 'B', 'C', 'D'],
                    'correct_answer': 1,
                    'explanation': 'Updated explanation.',
                }
                for i in range(1, 6)
            ]
        })
        mock_generate.return_value = updated_qz
        res_qz2 = self.client.post(reverse('generate-quiz', args=[self.lesson1.id]))
        self.assertEqual(res_qz2.status_code, status.HTTP_200_OK)
        self.assertFalse(res_qz2.data['cached'])
        self.assertEqual(res_qz2.data['questions'][0]['question'], 'Updated Q1')
        self.assertEqual(GeneratedQuizQuestion.objects.filter(user=self.user, lesson=self.lesson1).count(), 5)

    @patch('curriculum.views.generate_completion')
    def test_billed_error_logs_count_toward_user_and_global_cost_caps(self, mock_generate):
        from decimal import Decimal
        from ai_gateway.models import AiUsageLog

        self.config.daily_user_quota = 50
        self.config.lesson_cooldown_seconds = 0
        self.config.daily_user_cost_cap_usd = Decimal('0.0100')
        self.config.global_daily_cost_cap_usd = Decimal('0.0000')
        self.config.save()

        # Simulate a billed upstream call that returned malformed JSON (STATUS_ERROR with cost)
        AiUsageLog.objects.create(
            user=self.user,
            lesson=self.lesson1,
            feature=AiUsageLog.FEATURE_FLASHCARDS,
            status=AiUsageLog.STATUS_ERROR,
            cache_hit=False,
            provider='groq',
            estimated_cost_usd=Decimal('0.010000'),
        )

        self.client.force_authenticate(user=self.user)
        res_user = self.client.post(reverse('generate-quiz', args=[self.lesson2.id]))
        self.assertEqual(res_user.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(res_user.data['code'], 'daily_cost_cap_exceeded')

        # Switch to global cap and verify user2 is also blocked by user1's billed error spend
        self.config.daily_user_cost_cap_usd = Decimal('0.0000')
        self.config.global_daily_cost_cap_usd = Decimal('0.0100')
        self.config.save()

        self.client.force_authenticate(user=self.user2)
        res_global = self.client.post(reverse('generate-quiz', args=[self.lesson2.id]))
        self.assertEqual(res_global.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(res_global.data['code'], 'global_cost_cap_exceeded')
        mock_generate.assert_not_called()

    @patch('curriculum.views.generate_completion')
    def test_unpublished_lesson_returns_404_on_quiz_endpoints(self, mock_generate):
        draft_lesson = Lesson.objects.create(
            module=self.module, title='Draft Lesson', description='WIP', order=99, is_published=False
        )
        self.client.force_authenticate(user=self.user)
        self.assertEqual(
            self.client.post(reverse('generate-quiz', args=[draft_lesson.id])).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.post(
                reverse('evaluate-quiz', args=[draft_lesson.id]), {'answers': []}, format='json'
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        mock_generate.assert_not_called()



