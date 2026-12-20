# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0

from datetime import timedelta

from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.utils import timezone

from cohorts.models import Cohort
from enrollments.models import Enrollment
from progress.models import LessonProgress

from .business_reports import get_funnel, get_revenue


def percentage(value, total):
    if not total:
        return 0.0

    return round(value * 100 / total, 2)


def filtered_enrollments(
    cohort_id=None,
    start_date=None,
    end_date=None,
):
    queryset = Enrollment.objects.filter(
        status__in=["active", "completed"]
    )

    if cohort_id is not None:
        queryset = queryset.filter(cohort_id=cohort_id)

    if start_date:
        queryset = queryset.filter(
            enrolled_at__date__gte=start_date
        )

    if end_date:
        queryset = queryset.filter(
            enrolled_at__date__lte=end_date
        )

    return queryset


def get_cohort_health(
    cohort_id=None,
    start_date=None,
    end_date=None,
):
    enrollments = filtered_enrollments(
        cohort_id=cohort_id,
        start_date=start_date,
        end_date=end_date,
    )

    rows = (
        enrollments.values("cohort_id", "cohort__name")
        .annotate(
            total_learners=Count(
                "user_id", distinct=True
            ),
            completed_learners=Count(
                "user_id",
                filter=Q(status="completed"),
                distinct=True,
            ),
        )
        .order_by("cohort__name", "cohort_id")
    )

    return [
        {
            "cohort_id": row["cohort_id"],
            "cohort_name": row["cohort__name"],
            "total_learners": row["total_learners"],
            "completed_learners": row["completed_learners"],
            "completion_rate": percentage(
                row["completed_learners"],
                row["total_learners"],
            ),
        }
        for row in rows
    ]


def get_active_learners(
    cohort_id=None,
    start_date=None,
    end_date=None,
):
    """Count enrolled learners with recorded lesson activity."""

    end = end_date or timezone.localdate()
    start = start_date or end - timedelta(days=29)

    eligible = Enrollment.objects.filter(
        status__in=["active", "completed"],
        enrolled_at__date__lte=end,
    )

    if cohort_id is not None:
        eligible = eligible.filter(cohort_id=cohort_id)

    activity = LessonProgress.objects.filter(
        user_id__in=eligible.values("user_id"),
        updated_at__date__gte=start,
        updated_at__date__lte=end,
    )

    return {
        "count": activity.values(
            "user_id"
        ).distinct().count(),
        "start_date": start,
        "end_date": end,
        "scope": "platform_activity_of_enrolled_learners",
    }


def get_enrollment_trends(enrollments):
    rows = (
        enrollments.annotate(
            date=TruncDate("enrolled_at")
        )
        .values("date")
        .annotate(enrollments=Count("id"))
        .order_by("date")
    )

    return list(rows)


def get_business_analytics(
    cohort_id=None,
    start_date=None,
    end_date=None,
):
    filters = {
        "cohort_id": cohort_id,
        "start_date": start_date,
        "end_date": end_date,
    }

    enrollments = filtered_enrollments(**filters)

    totals = enrollments.aggregate(
        total_enrollments=Count("id"),
        unique_learners=Count(
            "user_id",
            distinct=True,
        ),
        completed_enrollments=Count(
            "id",
            filter=Q(status="completed"),
        ),
    )

    total = totals["total_enrollments"]
    completed = totals["completed_enrollments"]

    return {
        "overview": {
            **totals,
            "completion_rate": percentage(completed, total),
        },
        "activity": get_active_learners(**filters),
        "cohort_health": get_cohort_health(**filters),
        "enrollment_trends": get_enrollment_trends(
            enrollments
        ),
        "cohorts": list(
            Cohort.objects.order_by("name", "id")
            .values("id", "name")
        ),
        "revenue": get_revenue(**filters),
        "funnel": get_funnel(**filters),
    }
