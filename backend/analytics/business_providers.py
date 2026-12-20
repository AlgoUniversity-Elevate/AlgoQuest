# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0

import base64
import json
import logging
import os
from datetime import datetime, time, timedelta
from decimal import Decimal
from urllib.parse import urlencode
from urllib.request import (
    HTTPRedirectHandler,
    Request,
    build_opener,
)

from django.utils import timezone

logger = logging.getLogger(__name__)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def request_json(url, headers, payload=None):
    body = None

    if payload is not None:
        body = json.dumps(payload).encode()

    request = Request(
        url,
        data=body,
        headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
            **headers,
        },
    )

    with build_opener(NoRedirect()).open(
        request, timeout=10
    ) as response:
        return json.load(response)


def reporting_dates(start_date=None, end_date=None):
    end = end_date or timezone.localdate()
    start = start_date or end - timedelta(days=29)

    if start > end:
        raise ValueError("Invalid reporting dates")

    return start, end


def unavailable_funnel(reason):
    return {
        "available": False,
        "visits": None,
        "signups": None,
        "checkout": None,
        "paid": None,
        "reason": reason,
    }


def unavailable_revenue(reason):
    return {
        "available": False,
        "collections": None,
        "mrr": None,
        "refund_rate": None,
        "reason": reason,
    }


def get_posthog_funnel(
    cohort_id=None,
    start_date=None,
    end_date=None,
):
    project = os.getenv("POSTHOG_PROJECT_ID", "").strip()
    token = os.getenv(
        "POSTHOG_PERSONAL_API_KEY", ""
    ).strip()

    host = os.getenv(
        "POSTHOG_QUERY_HOST",
        "https://us.posthog.com",
    ).rstrip("/")

    if not project.isdigit() or not token:
        return unavailable_funnel(
            "PostHog reporting credentials are missing."
        )

    if host not in {
        "https://us.posthog.com",
        "https://eu.posthog.com",
    }:
        return unavailable_funnel(
            "Unsupported PostHog reporting host."
        )

    if cohort_id is not None:
        return unavailable_funnel(
            "Cohort attribution requires cohort tracking "
            "across the complete visitor journey."
        )

    try:
        start, end = reporting_dates(
            start_date, end_date
        )

        start_ts = int(
            timezone.make_aware(
                datetime.combine(start, time.min)
            ).timestamp()
        )

        end_ts = int(
            timezone.make_aware(
                datetime.combine(
                    end + timedelta(days=1),
                    time.min,
                )
            ).timestamp()
        )

        query = f"""
        SELECT
            countIf(stage >= 1),
            countIf(stage >= 2),
            countIf(stage >= 3),
            countIf(stage >= 4)
        FROM (
            SELECT
                person_id,
                windowFunnel(2592000)(
                    toDateTime(timestamp),
                    event = '$pageview',
                    event = 'user_signed_up',
                    event = 'checkout_started',
                    event = 'payment_verified'
                ) AS stage
            FROM events
            WHERE timestamp >= toDateTime({start_ts})
              AND timestamp < toDateTime({end_ts})
              AND event IN (
                  '$pageview',
                  'user_signed_up',
                  'checkout_started',
                  'payment_verified'
              )
            GROUP BY person_id
        )
        """

        result = request_json(
            f"{host}/api/projects/{project}/query/",
            {
                "Authorization": f"Bearer {token}",
            },
            {
                "query": {
                    "kind": "HogQLQuery",
                    "query": query,
                }
            },
        )

        row = result["results"][0]

        if len(row) != 4:
            raise ValueError("Unexpected funnel response")

        visits, signups, checkout, paid = map(int, row)

        if not visits >= signups >= checkout >= paid >= 0:
            raise ValueError("Invalid funnel counts")

        verified_tracking = (
            os.getenv("POSTHOG_PAYMENT_VERIFIED_ENABLED")
            == "true"
        )

        return {
            "available": True,
            "visits": visits,
            "signups": signups,
            "checkout": checkout,
            "paid": paid if verified_tracking else None,
            "reason": (
                ""
                if verified_tracking
                else "Verified payment tracking is unavailable."
            ),
        }

    except (OSError, ValueError, KeyError, IndexError, TypeError):
        logger.warning("PostHog reporting request failed")
        return unavailable_funnel(
            "PostHog reporting could not be retrieved."
        )


def razorpay_get(endpoint, params=None):
    key = os.getenv("RAZORPAY_KEY_ID", "").strip()
    secret = os.getenv("RAZORPAY_KEY_SECRET", "").strip()

    if not key or not secret:
        raise ValueError("Missing Razorpay credentials")

    credentials = base64.b64encode(
        f"{key}:{secret}".encode()
    ).decode()

    url = f"https://api.razorpay.com/v1/{endpoint}"

    if params:
        url += "?" + urlencode(params)

    return request_json(
        url,
        {"Authorization": f"Basic {credentials}"},
    )


def calculate_revenue(payments):
    gross = 0
    refunded = 0
    paid_count = 0
    refunded_count = 0
    seen = set()

    for payment in payments:
        payment_id = payment["id"]

        if payment_id in seen:
            continue

        seen.add(payment_id)

        if payment["status"] not in {
            "captured",
            "refunded",
        }:
            continue

        if payment["currency"] != "INR":
            raise ValueError("Unsupported payment currency")

        amount = payment["amount"]
        refund = payment["amount_refunded"]

        if (
            type(amount) is not int
            or type(refund) is not int
            or amount <= 0
            or refund < 0
            or refund > amount
        ):
            raise ValueError("Invalid payment amounts")

        gross += amount
        refunded += refund
        paid_count += 1

        if refund:
            refunded_count += 1

    return {
        "available": True,
        "collections": float(Decimal(gross) / 100),
        "net_collections": float(
            Decimal(gross - refunded) / 100
        ),
        "refund_amount": float(Decimal(refunded) / 100),
        "refund_rate": (
            round(refunded_count * 100 / paid_count, 2)
            if paid_count else 0.0
        ),
        "payment_count": paid_count,
        "mrr": None,
        "currency": "INR",
        "reason": "MRR requires verified subscription data.",
    }


def monthly_plan_value(plan, quantity=1):
    period = plan["period"]
    interval = int(plan["interval"])
    item = plan["item"]

    if item["currency"] != "INR":
        raise ValueError("Unsupported subscription currency")

    if interval <= 0 or quantity <= 0:
        raise ValueError("Invalid subscription interval")

    amount = Decimal(item["amount"]) * quantity / 100

    factors = {
        "daily": Decimal(365) / 12,
        "weekly": Decimal(52) / 12,
        "monthly": Decimal(1),
        "yearly": Decimal(1) / 12,
    }

    return amount * factors[period] / interval


def razorpay_pages(endpoint, params=None):
    skip = 0
    seen = set()

    for _ in range(100):
        result = razorpay_get(
            endpoint,
            {
                **(params or {}),
                "count": 100,
                "skip": skip,
            },
        )

        items = result["items"]

        if not isinstance(items, list):
            raise ValueError("Invalid Razorpay response")

        if not items:
            return

        for item in items:
            identity = item.get("id") or (
                item.get("entity_id"),
                item.get("settlement_id"),
                item.get("type"),
            )

            if identity in seen:
                raise ValueError("Duplicate report records")

            seen.add(identity)
            yield item

        skip += len(items)

        if len(items) < 100:
            return

    raise ValueError("Report exceeds pagination limit")


def get_current_mrr():
    plans = {}
    total = Decimal("0")

    for subscription in razorpay_pages("subscriptions"):
        if subscription["status"] != "active":
            continue

        plan_id = subscription["plan_id"]

        if not plan_id.replace("_", "").isalnum():
            raise ValueError("Invalid plan ID")

        if plan_id not in plans:
            plans[plan_id] = razorpay_get(
                f"plans/{plan_id}"
            )

        total += monthly_plan_value(
            plans[plan_id],
            int(subscription.get("quantity", 1)),
        )

    return float(total.quantize(Decimal("0.01")))


def get_settlement_report(year, month):
    credits = 0
    debits = 0
    settlements = {}

    for row in razorpay_pages(
        "settlements/recon/combined",
        {"year": year, "month": f"{month:02d}"},
    ):
        if not row["settled"]:
            continue

        if row["currency"] != "INR":
            raise ValueError("Unsupported settlement currency")

        settlement_id = row["settlement_id"]

        if not settlement_id:
            raise ValueError("Missing settlement ID")

        credit = int(row["credit"])
        debit = int(row["debit"])

        credits += credit
        debits += debit

        settlements[settlement_id] = (
            settlements.get(settlement_id, 0)
            + credit
            - debit
        )

    differences = {}

    for settlement_id, expected in settlements.items():
        if not settlement_id.replace("_", "").isalnum():
            raise ValueError("Invalid settlement ID")

        settlement = razorpay_get(
            f"settlements/{settlement_id}"
        )

        if settlement["status"] != "processed":
            raise ValueError("Settlement is not processed")

        actual = int(settlement["amount"])

        if actual != expected:
            differences[settlement_id] = (
                actual - expected
            )

    return {
        "year": year,
        "month": month,
        "credits": credits / 100,
        "debits": debits / 100,
        "net_settlement": (credits - debits) / 100,
        "settlement_count": len(settlements),
        "differences_paise": differences,
        "reconciled": bool(settlements) and not differences,
    }
