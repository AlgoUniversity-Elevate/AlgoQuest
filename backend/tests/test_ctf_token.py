# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import jwt
from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APITestCase

from cohorts.models import Cohort
from enrollments.models import Enrollment

SECRET = 'test-ctf-secret-that-is-at-least-32-bytes-long'


@override_settings(CTF_JWT_SECRET=SECRET)
class CtfTokenTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='ada@x.com', email='ada@x.com', password='Pass12345!')

    def test_requires_login(self):
        self.assertEqual(self.client.post('/api/ctf-token').status_code, 401)

    def test_claims(self):
        for slug, state in (('paid', 'active'), ('refunded', 'refunded')):
            cohort = Cohort.objects.create(
                name=slug, slug=slug, description='d', color='x', image='http://x.com/i.png',
                duration='1m', level='Beginner', start_date='now', price=1, original_price=2)
            Enrollment.objects.create(user=self.user, cohort=cohort, amount=1, status=state)
        self.client.force_authenticate(self.user)
        r = self.client.post('/api/ctf-token')
        self.assertEqual(r.status_code, 200)
        claims = jwt.decode(r.data['token'], SECRET, algorithms=['HS256'], audience='ctf', issuer='algoquest')
        self.assertEqual(claims['sub'], str(self.user.pk))
        self.assertEqual(claims['name'], 'ada')
        self.assertFalse(claims['is_staff'])
        self.assertEqual(claims['cohorts'], ['paid'])

    @override_settings(CTF_JWT_SECRET='')
    def test_unconfigured(self):
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.post('/api/ctf-token').status_code, 503)


@override_settings(CTF_JWT_SECRET=SECRET)
class CtfTokenIsNotAnApiCredentialTests(APITestCase):
    """A CTF token is only for the CTF service; it must not open the main API."""

    def test_ctf_token_is_rejected_by_the_main_api(self):
        user = get_user_model().objects.create_user(
            username='eve@x.com', email='eve@x.com', password='Pass12345!')
        self.client.force_authenticate(user)
        token = self.client.post('/api/ctf-token').json()['token']
        self.client.force_authenticate(None)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        self.assertEqual(self.client.post('/api/ctf-token').status_code, 401)
