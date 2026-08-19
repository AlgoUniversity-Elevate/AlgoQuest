"""Deterministic weekly-learning-activity aggregation. Computes facts only —
never calls the AI gateway or invents data."""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import List, Optional

from django.db.models import Min
from django.utils import timezone

from batches.models import BatchEnrollment
from curriculum.models import VideoNote
from enrollments.models import Enrollment

from .models import LessonProgress, MCQAttempt, UserStreak

# Other badges (quiz_master, half_way, course_complete, dedicated_learner)
# have no unlockedAt field, so can't be tied to a specific week.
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
    """Monday-Sunday week containing `week_start`, or the current local week.
    Returns (monday, sunday, range_start, range_end), a half-open interval."""
    anchor = week_start or timezone.localdate()
    monday = anchor - timedelta(days=anchor.weekday())
    sunday = monday + timedelta(days=6)
    range_start = timezone.make_aware(datetime.combine(monday, time.min))
    range_end = timezone.make_aware(datetime.combine(monday + timedelta(days=7), time.min))
    return monday, sunday, range_start, range_end


def _in_range(dt: Optional[datetime], range_start: datetime, range_end: datetime) -> bool:
    return dt is not None and range_start <= dt < range_end


def _early_bird_unlocked_at(user) -> Optional[datetime]:
    """Mirrors the profile badge list's early-bird rule: enrolled within 7
    days of the batch's start date."""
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
    """Deterministic weekly learning metrics for `user`. Pure read."""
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

    # Converted to local date so UTC storage can't split one day into two.
    active_dates = {timezone.localtime(dt).date() for dt in lesson_completions}
    active_dates |= {timezone.localtime(dt).date() for _, _, dt in mcq_rows}
    active_dates |= {timezone.localtime(dt).date() for dt in video_notes}
    active_days = len(active_dates)

    streak = UserStreak.objects.filter(user=user).only(
        'id', 'user_id', 'current_streak', 'week_unlocked_at', 'month_unlocked_at'
    ).first()
    # Current value only, not a per-week historical snapshot.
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
