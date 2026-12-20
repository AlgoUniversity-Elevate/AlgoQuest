# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0

import os
from decimal import Decimal
from unittest.mock import patch

from django.test import SimpleTestCase

from analytics.business_providers import (
    calculate_revenue,
    get_posthog_funnel,
    get_settlement_report,
    monthly_plan_value,
)


class BusinessProviderTests(SimpleTestCase):
    def payment(self, **changes):
        return {
            "id": "pay_test123",
            "currency": "INR",
            "amount": 100000,
            "amount_refunded": 0,
            "status": "captured",
            **changes,
        }

    def test_collections(self):
        result = calculate_revenue([self.payment()])
        self.assertEqual(result["collections"], 1000)

    def test_duplicate_payments(self):
        payment = self.payment()
        result = calculate_revenue([payment, payment])
        self.assertEqual(result["collections"], 1000)

    def test_failed_payment(self):
        result = calculate_revenue([
            self.payment(status="failed")
        ])
        self.assertEqual(result["collections"], 0)

    def test_partial_refund(self):
        result = calculate_revenue([
            self.payment(amount_refunded=25000)
        ])
        self.assertEqual(result["net_collections"], 750)
        self.assertEqual(result["refund_rate"], 100)

    def test_full_refund(self):
        result = calculate_revenue([
            self.payment(
                status="refunded",
                amount_refunded=100000,
            )
        ])
        self.assertEqual(result["net_collections"], 0)

    def test_empty_payment_list(self):
        result = calculate_revenue([])
        self.assertEqual(result["refund_rate"], 0)

    def test_invalid_refund(self):
        with self.assertRaises(ValueError):
            calculate_revenue([
                self.payment(amount_refunded=150000)
            ])

    def test_unsupported_currency(self):
        with self.assertRaises(ValueError):
            calculate_revenue([
                self.payment(currency="USD")
            ])

    def test_monthly_plan(self):
        plan = {
            "period": "monthly",
            "interval": 1,
            "item": {
                "currency": "INR",
                "amount": 50000,
            },
        }
        self.assertEqual(
            monthly_plan_value(plan),
            Decimal("500"),
        )

    def test_yearly_plan(self):
        plan = {
            "period": "yearly",
            "interval": 1,
            "item": {
                "currency": "INR",
                "amount": 1200000,
            },
        }
        self.assertEqual(
            monthly_plan_value(plan),
            Decimal("1000"),
        )

    @patch.dict(os.environ, {}, clear=True)
    def test_missing_posthog_credentials(self):
        result = get_posthog_funnel()
        self.assertFalse(result["available"])
        self.assertIsNone(result["paid"])

    @patch.dict(os.environ, {
        "POSTHOG_PROJECT_ID": "123",
        "POSTHOG_PERSONAL_API_KEY": "mock",
        "POSTHOG_QUERY_HOST": "https://us.posthog.com",
        "POSTHOG_PAYMENT_VERIFIED_ENABLED": "true",
    })
    @patch("analytics.business_providers.request_json")
    def test_posthog_funnel(self, request):
        request.return_value = {
            "results": [[100, 50, 20, 10]]
        }

        result = get_posthog_funnel()

        self.assertTrue(result["available"])
        self.assertEqual(result["visits"], 100)
        self.assertEqual(result["signups"], 50)
        self.assertEqual(result["checkout"], 20)
        self.assertEqual(result["paid"], 10)

    @patch.dict(os.environ, {
        "POSTHOG_PROJECT_ID": "123",
        "POSTHOG_PERSONAL_API_KEY": "mock",
        "POSTHOG_QUERY_HOST": "https://us.posthog.com",
    })
    @patch("analytics.business_providers.request_json")
    def test_posthog_timeout(self, request):
        request.side_effect = TimeoutError()
        result = get_posthog_funnel()
        self.assertFalse(result["available"])

    @patch("analytics.business_providers.razorpay_get")
    def test_settlement_reconciliation(self, request):
        request.side_effect = [
            {
                "items": [{
                    "entity_id": "pay_test",
                    "type": "payment",
                    "settled": True,
                    "currency": "INR",
                    "credit": 97000,
                    "debit": 0,
                    "settlement_id": "setl_test",
                }]
            },
            {
                "status": "processed",
                "amount": 97000,
            },
        ]

        result = get_settlement_report(2026, 12)

        self.assertTrue(result["reconciled"])
        self.assertEqual(result["net_settlement"], 970)
