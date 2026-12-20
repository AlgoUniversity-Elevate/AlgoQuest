# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


User = get_user_model()


class BusinessAnalyticsTests(APITestCase):

    def setUp(self):
        self.url = reverse("business-dashboard")

        self.staff_user = User(
            email="staff@example.com",
            is_staff=True,
            is_active=True,
        )

        self.regular_user = User(
            email="student@example.com",
            is_staff=False,
            is_active=True,
        )

    def test_unauthenticated_access(self):
        response = self.client.get(self.url)

        self.assertIn(
            response.status_code,
            [
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_403_FORBIDDEN,
            ],
        )

    def test_regular_user_access_denied(self):
        self.client.force_authenticate(
            user=self.regular_user
        )

        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_staff_user_access(self):
        self.client.force_authenticate(
            user=self.staff_user
        )

        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIn("cohort_health", response.data)

    def test_invalid_cohort_id(self):
        self.client.force_authenticate(
            user=self.staff_user
        )

        response = self.client.get(
            self.url,
            {"cohort_id": -1},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_empty_cohort_health(self):
        self.client.force_authenticate(
            user=self.staff_user
        )

        response = self.client.get(self.url)

        self.assertEqual(
            response.data["cohort_health"],
            [],
        )
