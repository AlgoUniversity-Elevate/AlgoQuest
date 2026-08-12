"""
Deterministic weekly-learning-activity aggregation for the Weekly Learning Recap
feature.

This module computes *facts only* — counts, an accuracy percentage, and
achievement-unlock timestamps read straight from existing tables. It never
calls the AI gateway and never invents data: a metric is only included here
if the underlying model/field genuinely supports it (see the architecture
audit for the full per-metric reliability breakdown). Presentation, tone, and
personalization are a caller's responsibility (frontend or, in a later phase,
the AI Learning Coach) — not this module's.

Entry point: compute_weekly_metrics(user, week_start=None) -> WeeklyMetrics
"""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import List, Optional

from django.db.models import Min
from django.utils import timezone

from batches.models import BatchEnrollment
from curriculum.models import VideoNote
from enrollments.models import Enrollment

from .models import LessonProgress, MCQAttempt, UserStreak

# Achievements that carry a genuine unlock timestamp today. The other badges
# surfaced elsewhere in the product (quiz_master, half_way, course_complete,
# dedicated_learner) are computed on-the-fly with no unlockedAt field, so they
# cannot be reliably attributed to a specific week — see the data-gaps audit.
_TIMESTAMPED_ACHIEVEMENT_IDS = ('first_step', 'week_warrior', 'month_champion', 'early_bird')


@dataclass(frozen=True)
class WeeklyAchievement:
    id: str
    unlocked_at: datetime

    def as_dict(self) -> dict:
        return {'id': self.id, 'unlockedAt': self.unlocked_at.isoformat()}


@dataclass(frozen=True)
class WeeklyMetrics:
    week_start: date
    week_end: date
    lessons_completed: int
    quizzes_attempted: int
    quiz_accuracy_pct: Optional[float]
    active_days: int
    current_streak: int
    achievements: List[WeeklyAchievement]

    def as_dict(self) -> dict:
        return {
            'week_start': self.week_start.isoformat(),
            'week_end': self.week_end.isoformat(),
            'lessons_completed': self.lessons_completed,
            'quizzes_attempted': self.quizzes_attempted,
            'quiz_accuracy_pct': self.quiz_accuracy_pct,
            'active_days': self.active_days,
            'current_streak': self.current_streak,
            'achievements': [a.as_dict() for a in self.achievements],
        }


def get_week_bounds(week_start: Optional[date] = None):
    """
    Resolve the Monday-Sunday week containing `week_start` (any weekday is
    accepted and normalized to that week's Monday), or the current local week
    if `week_start` is omitted.

    Returns (monday, sunday, range_start, range_end) where range_start/
    range_end are timezone-aware datetimes forming a half-open interval
    [Monday 00:00:00, next Monday 00:00:00) — this covers all of Sunday
    23:59:59.999999 without relying on a fragile "23:59:59" literal.
    """
    anchor = week_start or timezone.localdate()
    monday = anchor - timedelta(days=anchor.weekday())
    sunday = monday + timedelta(days=6)
    range_start = timezone.make_aware(datetime.combine(monday, time.min))
    range_end = timezone.make_aware(datetime.combine(monday + timedelta(days=7), time.min))
    return monday, sunday, range_start, range_end


def _in_range(dt: Optional[datetime], range_start: datetime, range_end: datetime) -> bool:
    return dt is not None and range_start <= dt < range_end


def _early_bird_unlocked_at(user) -> Optional[datetime]:
    """
    Mirrors the early-bird rule already used for the profile badge list
    (progress.views._get_profile): enrolled within 7 days of the enrolled
    batch's start date. Reimplemented here (read-only, two flat queries, no
    per-enrollment DB call) rather than importing from the view, since the
    view's logic isn't factored out as a reusable function.
    """
    enrollments = list(Enrollment.objects.filter(user=user).values_list('cohort_id', 'enrolled_at'))
    if not enrollments:
        return None

    cohort_ids = [cohort_id for cohort_id, _ in enrollments]
    batch_start_by_cohort = {}
    for cohort_id, start_date in BatchEnrollment.objects.filter(
        user=user, batch__cohort_id__in=cohort_ids
    ).values_list('batch__cohort_id', 'batch__start_date'):
        if start_date is not None:
            batch_start_by_cohort.setdefault(cohort_id, start_date)

    qualifying_at = [
        enrolled_at
        for cohort_id, enrolled_at in enrollments
        if cohort_id in batch_start_by_cohort
        and enrolled_at.date() <= batch_start_by_cohort[cohort_id] + timedelta(days=7)
    ]
    return min(qualifying_at) if qualifying_at else None


def _weekly_achievements(user, streak: Optional[UserStreak], range_start: datetime, range_end: datetime):
    achievements = []

    first_completion_at = LessonProgress.objects.filter(
        user=user, completed=True, completed_at__isnull=False,
    ).aggregate(first=Min('completed_at'))['first']
    if _in_range(first_completion_at, range_start, range_end):
        achievements.append(WeeklyAchievement('first_step', first_completion_at))

    if streak is not None:
        if _in_range(streak.week_unlocked_at, range_start, range_end):
            achievements.append(WeeklyAchievement('week_warrior', streak.week_unlocked_at))
        if _in_range(streak.month_unlocked_at, range_start, range_end):
            achievements.append(WeeklyAchievement('month_champion', streak.month_unlocked_at))

    early_bird_at = _early_bird_unlocked_at(user)
    if _in_range(early_bird_at, range_start, range_end):
        achievements.append(WeeklyAchievement('early_bird', early_bird_at))

    achievements.sort(key=lambda a: a.unlocked_at)
    return achievements


def compute_weekly_metrics(user, week_start: Optional[date] = None) -> WeeklyMetrics:
    """
    Deterministic weekly learning metrics for `user`. Pure read — no writes,
    no AI calls. Every field is sourced from a model/timestamp confirmed to
    exist and be populated in the current schema; there is deliberately no
    "study time" field here (see module docstring / audit for why).
    """
    monday, sunday, range_start, range_end = get_week_bounds(week_start)

    lesson_completions = list(
        LessonProgress.objects.filter(
            user=user, completed=True,
            completed_at__gte=range_start, completed_at__lt=range_end,
        ).values_list('completed_at', flat=True)
    )
    lessons_completed = len(lesson_completions)

    mcq_rows = list(
        MCQAttempt.objects.filter(
            user=user, attempted_at__gte=range_start, attempted_at__lt=range_end,
        ).values_list('score', 'total', 'attempted_at')
    )
    quizzes_attempted = len(mcq_rows)
    score_sum = sum(row[0] for row in mcq_rows)
    total_sum = sum(row[1] for row in mcq_rows)
    quiz_accuracy_pct = round(score_sum / total_sum * 100, 1) if total_sum > 0 else None

    video_notes = list(
        VideoNote.objects.filter(
            user=user, created_at__gte=range_start, created_at__lt=range_end,
        ).values_list('created_at', flat=True)
    )

    # "Active day" mirrors the same three signals the existing profile
    # activity heatmap already treats as activity (progress.views._get_profile)
    # — lesson completions, MCQ attempts, and video notes — converted to the
    # user's local calendar date so a day boundary can't split one real day
    # into two due to UTC storage.
    active_dates = {timezone.localtime(dt).date() for dt in lesson_completions}
    active_dates |= {timezone.localtime(dt).date() for _, _, dt in mcq_rows}
    active_dates |= {timezone.localtime(dt).date() for dt in video_notes}
    active_days = len(active_dates)

    streak = UserStreak.objects.filter(user=user).only(
        'id', 'user_id', 'current_streak', 'week_unlocked_at', 'month_unlocked_at'
    ).first()
    # UserStreak has no history — this is the streak's *current* value, not
    # what it was during the requested week. Only meaningful when week_start
    # is the current week; callers must not present it as a past-week fact.
    current_streak = streak.current_streak if streak else 0

    achievements = _weekly_achievements(user, streak, range_start, range_end)

    return WeeklyMetrics(
        week_start=monday,
        week_end=sunday,
        lessons_completed=lessons_completed,
        quizzes_attempted=quizzes_attempted,
        quiz_accuracy_pct=quiz_accuracy_pct,
        active_days=active_days,
        current_streak=current_streak,
        achievements=achievements,
    )
