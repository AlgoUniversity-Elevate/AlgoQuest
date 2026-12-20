# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import os
import tempfile

from cohorts.models import Cohort
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from enrollments.models import Enrollment
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

User = get_user_model()


class ProtectedMediaServingTests(TestCase):
    def setUp(self):
        self.temp_media = tempfile.TemporaryDirectory()
        self.notes_dir = os.path.join(self.temp_media.name, 'notes')
        os.makedirs(self.notes_dir, exist_ok=True)
        self.note_path = os.path.join(self.notes_dir, 'lecture1.pdf')
        with open(self.note_path, 'wb') as f:
            f.write(b'%PDF-1.4 fake pdf content')

        self.cohort = Cohort.objects.create(
            name='Test Cohort',
            slug='test-cohort',
            price=0,
            original_price=0,
        )
        self.enrolled_user = User.objects.create_user(
            username='student',
            email='student@example.com',
            password='TestPassword123!',
        )
        Enrollment.objects.create(
            user=self.enrolled_user,
            cohort=self.cohort,
            amount=0,
            status='active',
        )
        self.unenrolled_user = User.objects.create_user(
            username='unenrolled',
            email='unenrolled@example.com',
            password='TestPassword123!',
        )
        self.client = APIClient()

    def tearDown(self):
        self.temp_media.cleanup()

    def _auth_headers(self, user):
        token = str(AccessToken.for_user(user))
        return {'HTTP_AUTHORIZATION': f'Bearer {token}'}

    def test_anonymous_user_cannot_access_note_pdf_in_prod(self):
        with override_settings(DEBUG=False, MEDIA_ROOT=self.temp_media.name):
            resp = self.client.get('/media/notes/lecture1.pdf')
        self.assertEqual(resp.status_code, 401)
        self.assertNotIn('X-Accel-Redirect', resp)
        self.assertNotEqual(resp.get('Access-Control-Allow-Origin'), '*')

    def test_unenrolled_user_cannot_access_note_pdf_in_prod(self):
        with override_settings(DEBUG=False, MEDIA_ROOT=self.temp_media.name):
            resp = self.client.get(
                '/media/notes/lecture1.pdf',
                **self._auth_headers(self.unenrolled_user),
            )
        self.assertEqual(resp.status_code, 403)
        self.assertNotIn('X-Accel-Redirect', resp)

    def test_enrolled_student_can_open_note_pdf_in_prod_without_wildcard_cors(self):
        with override_settings(DEBUG=False, MEDIA_ROOT=self.temp_media.name):
            resp = self.client.get(
                '/media/notes/lecture1.pdf',
                **self._auth_headers(self.enrolled_user),
            )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp['X-Accel-Redirect'], '/protected_media/notes/lecture1.pdf')
        self.assertEqual(resp['X-Frame-Options'], 'SAMEORIGIN')
        self.assertEqual(resp['Content-Security-Policy'], "frame-ancestors 'self'")
        self.assertNotIn('Access-Control-Allow-Origin', resp)
