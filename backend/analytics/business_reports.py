# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0

import json
import os
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from django.utils import timezone

from enrollments.models import Enrollment

from .business_providers import (
    calculate_revenue,
    get_current_mrr,
    get_posthog_funnel,
    get_settlement_report,
    razorpay_get,
    unavailable_revenue,
)


def report_path():
    return Path(
        os.getenv(
            "BUSINESS_REPORT_PATH",
            str(Path.home() / ".algoquest-reports" / "report.json"),
        )
    )


def save_report(report):
    path = report_path()
    path.parent.mkdir(
        parents=True, exist_ok=True, mode=0o700
    )

    with tempfile.NamedTemporaryFile(
        mode="w",
        dir=path.parent,
        delete=False,
    ) as temp:
        json.dump(report, temp)
        filename = temp.name

    os.replace(filename, path)


def refresh_razorpay_report():
    if not (
        os.getenv("RAZORPAY_KEY_ID")
        and os.getenv("RAZORPAY_KEY_SECRET")
    ):
        raise ValueError("Razorpay credentials missing")

    payments = []
    seen = set()

    records = (
        Enrollment.objects.exclude(payment_id="")
        .values("payment_id", "order_id", "cohort_id")
    )

    for record in records.iterator():
        payment_id = record["payment_id"]

        if (
            not payment_id.startswith("pay_")
            or not payment_id.replace("_", "").isalnum()
        ):
            raise ValueError("Invalid payment reference")

        if payment_id in seen:
            raise ValueError("Duplicate enrollment payment ID")

        seen.add(payment_id)

        payment = razorpay_get(f"payments/{payment_id}")

        if payment["id"] != payment_id:
            raise ValueError("Payment reference mismatch")

        if (
            record["order_id"]
            and payment.get("order_id") != record["order_id"]
        ):
            raise ValueError("Payment order mismatch")

        payments.append({
            "id": payment_id,
            "cohort_id": record["cohort_id"],
            "status": payment["status"],
            "currency": payment["currency"],
            "amount": payment["amount"],
            "amount_refunded": payment["amount_refunded"],
            "created_at": payment["created_at"],
        })

    calculate_revenue(payments)

    mrr = None

    if os.getenv("RAZORPAY_SUBSCRIPTIONS_ENABLED") == "true":
        mrr = get_current_mrr()

    report = {
        "created_at": timezone.now().isoformat(),
        "payments": payments,
        "mrr": mrr,
    }

    save_report(report)

    return len(payments)


def get_revenue(
    cohort_id=None,
    start_date=None,
    end_date=None,
):
    try:
        report = json.loads(report_path().read_text())
        generated = datetime.fromisoformat(
            report["created_at"]
        )

        if timezone.now() - generated > timedelta(hours=24):
            return unavailable_revenue(
                "The Razorpay report needs refreshing."
            )

        selected = []

        for payment in report["payments"]:
            if (
                cohort_id is not None
                and payment["cohort_id"] != cohort_id
            ):
                continue

            payment_date = datetime.fromtimestamp(
                payment["created_at"],
                tz=timezone.get_current_timezone(),
            ).date()

            if start_date and payment_date < start_date:
                continue

            if end_date and payment_date > end_date:
                continue

            selected.append(payment)

        result = calculate_revenue(selected)

        if (
            cohort_id is None
            and start_date is None
            and end_date is None
        ):
            result["mrr"] = report.get("mrr")

        result["updated_at"] = report["created_at"]

        if result["mrr"] is not None:
            result["reason"] = ""

        return result

    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        OverflowError,
    ):
        return unavailable_revenue(
            "A verified Razorpay report is unavailable."
        )


def get_funnel(**filters):
    return get_posthog_funnel(**filters)


def reconcile_month(year, month):
    if not 1 <= month <= 12:
        raise ValueError("Invalid month")

    return get_settlement_report(year, month)
