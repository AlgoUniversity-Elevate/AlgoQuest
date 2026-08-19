"""Persistence and generation lifecycle for the Weekly Learning Recap.
Reads (get_or_compute_weekly_recap) never call the AI; only
generate_weekly_recap_insight does, via the CAS in _claim_for_generation."""
import logging
from datetime import timedelta
from typing import List, NamedTuple, Optional

from django.db.models import Q
from django.utils import timezone

from .ai_learning_coach import get_weekly_ai_insights
from .models import WeeklyRecap
from .module_performance import ModulePerformance, compute_module_performance
from .weekly_recap import WeeklyMetrics, compute_weekly_metrics, get_week_bounds
from .weekly_recap_staleness import evidence_changed_meaningfully

logger = logging.getLogger(__name__)

# Cooldown before a stuck/stale row is reclaimable; FAILED has none.
AI_RETRY_COOLDOWN = timedelta(minutes=10)


class WeeklyRecapContext(NamedTuple):
    """None fields mean a frozen historical week."""
    recap: WeeklyRecap
    is_current_week: bool
    metrics: Optional[WeeklyMetrics]
    module_performance: Optional[List[ModulePerformance]]


def _metrics_snapshot(metrics: WeeklyMetrics, module_performance: List[ModulePerformance]) -> dict:
    """Shape persisted to WeeklyRecap.metrics and ai_evidence_snapshot."""
    return {
        'lessons_completed': metrics.lessons_completed,
        'quizzes_attempted': metrics.quizzes_attempted,
        'quiz_accuracy_pct': metrics.quiz_accuracy_pct,
        'active_days': metrics.active_days,
        'current_streak': metrics.current_streak,
        'achievements': [
            {'id': a.id, 'unlocked_at': a.unlocked_at.isoformat()}
            for a in metrics.achievements
        ],
        'module_performance': [mp.as_dict() for mp in module_performance],
    }


def _claim_for_generation(recap: WeeklyRecap) -> bool:
    """Atomic CAS: flips ai_status to GENERATING only if NOT_GENERATED,
    FAILED, or GENERATING/GENERATED past AI_RETRY_COOLDOWN. The conditional
    UPDATE ensures only one concurrent caller ever wins."""
    cutoff = timezone.now() - AI_RETRY_COOLDOWN
    updated = WeeklyRecap.objects.filter(pk=recap.pk).filter(
        Q(ai_status__in=[WeeklyRecap.AiStatus.NOT_GENERATED, WeeklyRecap.AiStatus.FAILED])
        | Q(
            ai_status__in=[WeeklyRecap.AiStatus.GENERATING, WeeklyRecap.AiStatus.GENERATED],
            ai_attempted_at__lt=cutoff,
        )
    ).update(ai_status=WeeklyRecap.AiStatus.GENERATING, ai_attempted_at=timezone.now())
    return updated == 1


def _is_current_week(monday) -> bool:
    """True if `monday` is the current week's Monday."""
    current_monday, _, _, _ = get_week_bounds(None)
    return monday == current_monday


def get_or_compute_weekly_recap(user, week_start=None) -> WeeklyRecapContext:
    """Read-only; creates the row if needed, never calls the AI."""
    monday, sunday, _, _ = get_week_bounds(week_start)
    is_current = _is_current_week(monday)

    recap = WeeklyRecap.objects.filter(user=user, week_start=monday).first()

    # Historical recaps are frozen.
    if not is_current and recap is not None:
        return WeeklyRecapContext(recap, is_current, None, None)

    fresh_metrics = compute_weekly_metrics(user, week_start=monday)
    fresh_module_performance = compute_module_performance(user, week_start=monday)
    snapshot = _metrics_snapshot(fresh_metrics, fresh_module_performance)

    recap, created = WeeklyRecap.objects.get_or_create(
        user=user, week_start=monday,
        defaults={'week_end': sunday, 'metrics': snapshot},
    )
    if not created and recap.metrics != snapshot:
        recap.metrics = snapshot
        recap.save(update_fields=['metrics', 'updated_at'])

    return WeeklyRecapContext(recap, is_current, fresh_metrics, fresh_module_performance)


def compute_ai_state(ctx: WeeklyRecapContext) -> str:
    """Derived, never persisted; historical GENERATED is always 'current'."""
    recap = ctx.recap
    if recap.ai_status == WeeklyRecap.AiStatus.NOT_GENERATED:
        return 'no_insight'
    if recap.ai_status == WeeklyRecap.AiStatus.GENERATING:
        return 'generating'
    if recap.ai_status == WeeklyRecap.AiStatus.FAILED:
        return 'failed'
    if ctx.is_current_week and evidence_changed_meaningfully(
        recap.ai_evidence_snapshot, ctx.module_performance or []
    ):
        return 'stale'
    return 'current'


def generate_weekly_recap_insight(user) -> WeeklyRecapContext:
    """Explicit, current-week-only (re)generation; no-ops if not stale."""
    ctx = get_or_compute_weekly_recap(user, week_start=None)
    recap = ctx.recap
    state = compute_ai_state(ctx)

    if state == 'current':
        return ctx

    if not _claim_for_generation(recap):
        return ctx

    ai_result = get_weekly_ai_insights(ctx.metrics, ctx.module_performance)

    if ai_result is not None:
        evidence_snapshot = [mp.as_dict() for mp in ctx.module_performance]
        WeeklyRecap.objects.filter(pk=recap.pk, ai_status=WeeklyRecap.AiStatus.GENERATING).update(
            ai_insights=ai_result,
            ai_evidence_snapshot=evidence_snapshot,
            ai_status=WeeklyRecap.AiStatus.GENERATED,
        )
        recap.ai_insights = ai_result
        recap.ai_evidence_snapshot = evidence_snapshot
        recap.ai_status = WeeklyRecap.AiStatus.GENERATED
        logger.info(
            'Weekly AI Coach: generation succeeded for user_id=%s week=%s', user.pk, recap.week_start,
        )
    else:
        WeeklyRecap.objects.filter(pk=recap.pk, ai_status=WeeklyRecap.AiStatus.GENERATING).update(
            ai_status=WeeklyRecap.AiStatus.FAILED,
        )
        recap.ai_status = WeeklyRecap.AiStatus.FAILED
        logger.warning(
            'Weekly AI Coach: generation failed for user_id=%s week=%s; immediately retryable',
            user.pk, recap.week_start,
        )

    return ctx


def serialize_recap(recap: WeeklyRecap, ai_state: str) -> dict:
    """camelCase API response shape."""
    metrics = recap.metrics
    ai = recap.ai_insights
    return {
        'weekStart': recap.week_start.isoformat(),
        'weekEnd': recap.week_end.isoformat(),
        'lessonsCompleted': metrics['lessons_completed'],
        'quizzesAttempted': metrics['quizzes_attempted'],
        'quizAccuracyPct': metrics['quiz_accuracy_pct'],
        'activeDays': metrics['active_days'],
        'currentStreak': metrics['current_streak'],
        'achievements': [
            {'id': a['id'], 'unlockedAt': a['unlocked_at']}
            for a in metrics['achievements']
        ],
        # older rows may lack this key
        'modulePerformance': [
            {
                'moduleId': mp['module_id'],
                'moduleTitle': mp['module_title'],
                'weeklyAttempts': mp['weekly_attempts'],
                'weeklyAccuracyPct': mp['weekly_accuracy_pct'],
                'allTimeAttempts': mp['all_time_attempts'],
                'allTimeAccuracyPct': mp['all_time_accuracy_pct'],
                'allTimeLatestAccuracyPct': mp['all_time_latest_accuracy_pct'],
                'evidenceStrength': mp['evidence_strength'],
            }
            for mp in metrics.get('module_performance', [])
        ],
        'aiInsights': (
            {
                'headline': ai['headline'],
                'summary': ai['summary'],
                'strongestArea': ai['strongest_area'],
                'focusArea': ai['focus_area'],
                'focusReason': ai['focus_reason'],
                'recommendation': ai['recommendation'],
                'nextWeekGoal': ai['next_week_goal'],
            }
            if ai is not None else None
        ),
        'aiState': ai_state,
    }
