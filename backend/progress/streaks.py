# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0

from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from .models import UserStreak


@transaction.atomic
def record_streak_activity(user):
    now = timezone.now()
    today = now.date()
    yesterday = today - timedelta(days=1)

    streak, _ = UserStreak.objects.select_for_update().get_or_create(
        user=user
    )

    if streak.last_active_date == today:
        return streak.current_streak

    if streak.last_active_date == yesterday:
        streak.current_streak += 1
    else:
        streak.current_streak = 1

    streak.longest_streak = max(
        streak.longest_streak,
        streak.current_streak
    )

    streak.last_active_date = today
    streak.total_active_days += 1

    if streak.current_streak >= 7 and not streak.week_unlocked_at:
        streak.week_unlocked_at = now

    if streak.current_streak >= 30 and not streak.month_unlocked_at:
        streak.month_unlocked_at = now

    streak.save()

    return streak.current_streak