from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings

from analytics import client, events

User = get_user_model()


@override_settings(POSTHOG_ENABLED=True)
class TrackTests(TestCase):
    def test_authenticated_user_id_is_distinct_id(self):
        user = User.objects.create_user('u1', 'u1@example.com', 'pw')
        with patch('analytics.client.posthog.capture') as cap:
            client.track(events.USER_LOGGED_IN, user=user, properties={'method': 'password'})
        args, kwargs = cap.call_args
        self.assertEqual(args[0], 'user_logged_in')
        self.assertEqual(kwargs['distinct_id'], str(user.pk))
        self.assertEqual(kwargs['properties']['method'], 'password')

    def test_anonymous_falls_back_to_frontend_header(self):
        request = RequestFactory().post('/x', HTTP_X_POSTHOG_DISTINCT_ID='anon-123')
        request.user = SimpleNamespace(is_authenticated=False)
        with patch('analytics.client.posthog.capture') as cap:
            client.track(events.LOGIN_FAILED, request=request)
        self.assertEqual(cap.call_args.kwargs['distinct_id'], 'anon-123')
        self.assertNotIn('$process_person_profile', cap.call_args.kwargs['properties'])

    def test_unattributable_event_is_personless(self):
        with patch('analytics.client.posthog.capture') as cap:
            client.track(events.LOGIN_FAILED)
        self.assertFalse(cap.call_args.kwargs['properties']['$process_person_profile'])

    def test_never_raises(self):
        with patch('analytics.client.posthog.capture', side_effect=RuntimeError('boom')):
            client.track(events.LOGIN_FAILED)  # must not raise

    @override_settings(POSTHOG_IDENTIFY_PII=True)
    def test_identify_omits_phone_and_respects_pii_flag(self):
        user = User.objects.create_user('u2', 'u2@example.com', 'pw', phone='9999999999')
        with patch('analytics.client.posthog.set') as st:
            client.identify(user)
        props = st.call_args.kwargs['properties']
        self.assertEqual(props['email'], 'u2@example.com')
        self.assertNotIn('phone', props)
        with override_settings(POSTHOG_IDENTIFY_PII=False), patch('analytics.client.posthog.set') as st:
            client.identify(user)
        self.assertNotIn('email', st.call_args.kwargs['properties'])


class DisabledTests(SimpleTestCase):
    @override_settings(POSTHOG_ENABLED=False)
    def test_noop_when_disabled(self):
        with patch('analytics.client.posthog.capture') as cap:
            client.track(events.LOGIN_FAILED)
        cap.assert_not_called()
