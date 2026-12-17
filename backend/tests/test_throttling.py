# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework.throttling import SimpleRateThrottle

User = get_user_model()


def throttle_rates(**rates):
    return patch.dict(SimpleRateThrottle.THROTTLE_RATES, rates)


class ThrottlingTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            username="throttle@example.com",
            email="throttle@example.com",
            password="StrongPassword123!",
            first_name="Throttle",
        )

    def tearDown(self):
        cache.clear()

    def test_anon_default_throttle(self):
        url = reverse("cohorts-list")
        with throttle_rates(anon="2/min"):
            for _ in range(2):
                res = self.client.get(url)
                self.assertNotEqual(res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

            res = self.client.get(url)
            self.assertEqual(res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
            self.assertIn("Retry-After", res)

    def test_user_default_throttle(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("me")
        with throttle_rates(user="2/min"):
            for _ in range(2):
                res = self.client.get(url)
                self.assertEqual(res.status_code, status.HTTP_200_OK)

            res = self.client.get(url)
            self.assertEqual(res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
            self.assertIn("Retry-After", res)

    def test_login_throttle(self):
        url = reverse("login")
        payload = {"email": "nobody@example.com", "password": "wrong"}
        with throttle_rates(login="2/min"):
            for _ in range(2):
                res = self.client.post(url, payload, format="json")
                self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

            res = self.client.post(url, payload, format="json")
            self.assertEqual(res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
            self.assertIn("Retry-After", res)

    def test_login_throttle_cannot_be_bypassed_with_auth_header(self):
        # AnonRateThrottle skips authenticated requests; IPRateThrottle shouldn't.
        self.client.force_authenticate(user=self.user)
        url = reverse("login")
        payload = {"email": "nobody@example.com", "password": "wrong"}
        with throttle_rates(login="2/min"):
            for _ in range(2):
                self.client.post(url, payload, format="json")

            res = self.client.post(url, payload, format="json")
            self.assertEqual(res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
            self.assertIn("Retry-After", res)

    def test_signup_throttle(self):
        url = reverse("signup")
        with throttle_rates(signup="2/min"):
            for _ in range(2):
                res = self.client.post(url, {}, format="json")
                self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

            res = self.client.post(url, {}, format="json")
            self.assertEqual(res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def test_auth_scope_throttle(self):
        url = reverse("forgot-password")
        with throttle_rates(auth="2/min"):
            for _ in range(2):
                res = self.client.post(url, {"email": "nobody@example.com"}, format="json")
                self.assertEqual(res.status_code, status.HTTP_200_OK)

            res = self.client.post(url, {"email": "nobody@example.com"}, format="json")
            self.assertEqual(res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def test_otp_scope_throttle(self):
        url = reverse("request-otp")
        with throttle_rates(otp="2/min"):
            for _ in range(2):
                res = self.client.post(url, {"email": "nobody@example.com"}, format="json")
                self.assertNotEqual(res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

            res = self.client.post(url, {"email": "nobody@example.com"}, format="json")
            self.assertEqual(res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def test_ai_scope_throttle(self):
        self.client.force_authenticate(user=self.user)
        flashcards_url = reverse("generate-flashcards", args=[99999])
        quiz_url = reverse("generate-quiz", args=[99999])
        with throttle_rates(ai="2/hour"):
            self.assertEqual(self.client.post(flashcards_url).status_code, status.HTTP_404_NOT_FOUND)
            self.assertEqual(self.client.post(quiz_url).status_code, status.HTTP_404_NOT_FOUND)

            res = self.client.post(flashcards_url)
            self.assertEqual(res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
