from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase

from security.models import SecurityEvent
from security.views import VALID_EVENT_TYPES
from test_support.factories import create_user


class SecurityEventModelTests(TestCase):
    def test_str(self):
        user = create_user(email='sec@example.com')
        event = SecurityEvent.objects.create(
            user=user,
            event_type='tab_hidden',
            cohort_slug='test-cohort',
        )
        self.assertIn('sec@example.com', str(event))
        self.assertIn('tab_hidden', str(event))


class ValidEventTypesTests(TestCase):
    def test_matches_model_choices(self):
        model_types = {t[0] for t in SecurityEvent.EVENT_TYPES}
        self.assertEqual(VALID_EVENT_TYPES, model_types)


class LogEventViewTests(APITestCase):
    def setUp(self):
        self.user = create_user()
        self.client.force_authenticate(user=self.user)

    def test_requires_event_type(self):
        response = self.client.post('/api/security/log', {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_rejects_invalid_event_type(self):
        response = self.client.post('/api/security/log', {
            'event_type': 'invalid_type',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_logs_valid_event(self):
        response = self.client.post('/api/security/log', {
            'event_type': 'tab_hidden',
            'cohort_slug': 'my-cohort',
            'lesson_id': 42,
            'metadata': {'source': 'test'},
        }, format='json', HTTP_X_FORWARDED_FOR='203.0.113.1, 70.41.3.18')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        event = SecurityEvent.objects.get(user=self.user)
        self.assertEqual(event.event_type, 'tab_hidden')
        self.assertEqual(event.ip_address, '203.0.113.1')

    def test_requires_authentication(self):
        self.client.force_authenticate(user=None)
        response = self.client.post('/api/security/log', {
            'event_type': 'tab_hidden',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ListEventsViewTests(APITestCase):
    def setUp(self):
        self.admin = create_user(email='admin@example.com', is_staff=True, is_superuser=True)
        self.user = create_user(email='regular@example.com')
        SecurityEvent.objects.create(user=self.user, event_type='tab_hidden')

    def test_admin_can_list_events(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.get('/api/security/events')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total'], 1)

    def test_non_admin_forbidden(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get('/api/security/events')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_filter_by_email(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.get('/api/security/events', {'email': 'regular@'})
        self.assertEqual(response.data['total'], 1)
        response = self.client.get('/api/security/events', {'email': 'nobody@'})
        self.assertEqual(response.data['total'], 0)
