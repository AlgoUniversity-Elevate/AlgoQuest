# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from analytics.services import percentage


User = get_user_model()


class BusinessMetricsTests(APITestCase):

    def setUp(self):
        self.url = reverse("business-dashboard")

        self.staff = User(
            email="analytics@example.com",
            is_staff=True,
            is_active=True,
        )

        self.client.force_authenticate(user=self.staff)

    def test_percentage(self):
        self.assertEqual(percentage(25, 100), 25.0)

    def test_zero_denominator(self):
        self.assertEqual(percentage(0, 0), 0.0)

    def test_rounding(self):
        self.assertEqual(percentage(1, 3), 33.33)

    def test_invalid_date_range(self):
        response = self.client.get(
            self.url,
            {
                "start_date": "2026-12-20",
                "end_date": "2026-01-01",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_invalid_date_format(self):
        response = self.client.get(
            self.url,
            {"start_date": "invalid"},
        )

        self.assertEqual(response.status_code, 400)

    def test_valid_date_range(self):
        response = self.client.get(
            self.url,
            {
                "start_date": "2026-01-01",
                "end_date": "2026-12-20",
            },
        )

        self.assertEqual(response.status_code, 200)

    def test_dashboard_structure(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        for field in [
            "overview",
            "activity",
            "cohort_health",
            "enrollment_trends",
            "revenue",
            "funnel",
            "cohorts",
        ]:
            self.assertIn(field, response.data)

    def test_empty_metrics(self):
        response = self.client.get(self.url)

        self.assertEqual(
            response.data["overview"]["total_enrollments"],
            0,
        )

        self.assertEqual(
            response.data["activity"]["count"],
            0,
        )

    def test_unavailable_financial_data(self):
        response = self.client.get(self.url)

        self.assertFalse(
            response.data["revenue"]["available"]
        )

        self.assertIsNone(
            response.data["revenue"]["collections"]
        )

    def test_post_request_denied(self):
        response = self.client.post(self.url, {})

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )
