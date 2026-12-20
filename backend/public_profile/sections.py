# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Data for each public section. Reuses existing progress and showcase data."""
from progress.models import UserStreak
from showcase.models import ProjectSubmission


def _streak(user):
    return UserStreak.objects.filter(user=user).first()


def get_streak(user):
    s = _streak(user)
    if not s:
        return {"current": 0, "longest": 0, "total_active_days": 0}
    return {
        "current": s.current_streak,
        "longest": s.longest_streak,
        "total_active_days": s.total_active_days,
    }


def get_badges(user):
    s = _streak(user)
    badges = []
    if s and s.week_unlocked_at:
        badges.append({"name": "Weekly streak", "unlocked_at": s.week_unlocked_at.isoformat()})
    if s and s.month_unlocked_at:
        badges.append({"name": "Monthly streak", "unlocked_at": s.month_unlocked_at.isoformat()})
    return badges


def get_projects(user):
    # Only approved projects (the ones already shown on the public wall).
    # Never expose the submitter's email or other private fields.
    qs = ProjectSubmission.objects.filter(
        user=user, status=ProjectSubmission.STATUS_APPROVED
    ).order_by("-submitted_at")
    return [
        {
            "id": p.id,
            "title": p.project_title,
            "description": p.short_description,
            "tech_stack": p.tech_stack,
            "github_url": p.project_github_url,
            "demo_video_link": p.demo_video_link,
        }
        for p in qs
    ]


def get_certificates(user):
    return []
