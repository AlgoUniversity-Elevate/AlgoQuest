"""
Persistence and generation lifecycle for the Weekly Learning Recap.

Reading and generating are split:

  get_or_compute_weekly_recap(user, week_start=None)
      Read-only, never calls the AI. Recomputes metrics live for the
      current week; a historical week is frozen once resolved.

  generate_weekly_recap_insight(user)
      Explicit, student-triggered generation for the current week only
      (see progress.views.generate_weekly_recap_view). No-ops if the
      insight isn't stale. Shares one CAS claim (_claim_for_generation)
      with every generation path, so only one is ever in flight per
      (user, week); FAILED has no cooldown, GENERATING/GENERATED do.

serialize_recap(recap, ai_state) builds the camelCase API response.
compute_ai_state(ctx) derives no_insight/generating/current/stale/failed
without persisting it -- see weekly_recap_staleness for how stale is decided.
"""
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

# Cooldown before a stuck GENERATING row or a stale GENERATED row can be
# reclaimed. Not applied to FAILED or NOT_GENERATED -- an explicit "Try
# Again" always retries immediately; see _claim_for_generation.
AI_RETRY_COOLDOWN = timedelta(minutes=10)


class WeeklyRecapContext(NamedTuple):
    """Everything a caller needs after resolving a week's recap.
    metrics/module_performance are None for a frozen historical week."""
    recap: WeeklyRecap
    is_current_week: bool
    metrics: Optional[WeeklyMetrics]
    module_performance: Optional[List[ModulePerformance]]


def _metrics_snapshot(metrics: WeeklyMetrics, module_performance: List[ModulePerformance]) -> dict:
    """
    The deterministic shape persisted to WeeklyRecap.metrics and returned
    by the API. module_performance is captured as-is, so a later module
    rename never changes an already-generated week's numbers -- also the
    exact shape ai_evidence_snapshot stores.
    """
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
    """
    Atomically flips ai_status to GENERATING if this row is eligible:
      * NOT_GENERATED, or
      * FAILED -- no cooldown, an explicit "Try Again" always retries
        immediately, or
      * GENERATING/GENERATED older than AI_RETRY_COOLDOWN (stuck attempt
        or stale insight up for refresh).

    The conditional UPDATE is the compare-and-swap: the WHERE clause is
    checked and applied atomically by the database, so under a race only
    one caller can ever flip the row -- the loser's UPDATE matches zero
    rows once the winner's has committed. No lock is held across the slow
    external AI call. A second "Try Again" fired while the first is still
    mid-flight finds the row already GENERATING, not FAILED, so it just
    reports back the in-flight state instead of starting a second call.
    """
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
    """True iff `monday` (already normalized via get_week_bounds) is the
    same Monday get_week_bounds(None) resolves to right now."""
    current_monday, _, _, _ = get_week_bounds(None)
    return monday == current_monday


def get_or_compute_weekly_recap(user, week_start=None) -> WeeklyRecapContext:
    """
    Resolves `user`'s week containing `week_start` (or the current local
    week), creating it if needed. Never claims or calls the AI -- see the
    module docstring for the full read/generate split.
    """
    monday, sunday, _, _ = get_week_bounds(week_start)
    is_current = _is_current_week(monday)

    recap = WeeklyRecap.objects.filter(user=user, week_start=monday).first()

    # Historical recaps stay frozen once they exist; only a week with no
    # row yet needs the initial compute below.
    if not is_current and recap is not None:
        return WeeklyRecapContext(recap, is_current, None, None)

    fresh_metrics = compute_weekly_metrics(user, week_start=monday)
    fresh_module_performance = compute_module_performance(user, week_start=monday)
    snapshot = _metrics_snapshot(fresh_metrics, fresh_module_performance)

    # get_or_create handles the create-race atomically, so concurrent
    # first requests share one row.
    recap, created = WeeklyRecap.objects.get_or_create(
        user=user, week_start=monday,
        defaults={'week_end': sunday, 'metrics': snapshot},
    )
    if not created and recap.metrics != snapshot:
        recap.metrics = snapshot
        recap.save(update_fields=['metrics', 'updated_at'])

    return WeeklyRecapContext(recap, is_current, fresh_metrics, fresh_module_performance)


def compute_ai_state(ctx: WeeklyRecapContext) -> str:
    """
    Derived, never persisted -- recomputed from ai_status plus, for the
    current week only, a fresh staleness check. A historical GENERATED
    row is always 'current': it's frozen, nothing to compare it against.
    """
    recap = ctx.recap
    if recap.ai_status == WeeklyRecap.AiStatus.NOT_GENERATED:
        return 'no_insight'
    if recap.ai_status == WeeklyRecap.AiStatus.GENERATING:
        return 'generating'
    if recap.ai_status == WeeklyRecap.AiStatus.FAILED:
        return 'failed'
    # GENERATED
    if ctx.is_current_week and evidence_changed_meaningfully(
        recap.ai_evidence_snapshot, ctx.module_performance or []
    ):
        return 'stale'
    return 'current'


def generate_weekly_recap_insight(user) -> WeeklyRecapContext:
    """
    Explicit, student-triggered (re)generation for the current week —
    there's no week_start parameter, so a historical week can't be
    targeted. No-ops if the current insight isn't actually stale; the
    backend re-derives that itself rather than trusting the frontend.
    Returns the same WeeklyRecapContext it computed internally, so the
    caller doesn't need a second metrics/module-performance computation
    just to derive the post-attempt aiState.
    """
    ctx = get_or_compute_weekly_recap(user, week_start=None)
    recap = ctx.recap
    state = compute_ai_state(ctx)

    if state == 'current':
        return ctx  # nothing to regenerate; no AI call spent

    if not _claim_for_generation(recap):
        return ctx  # a concurrent request is already generating, or we're cooling down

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
    """
    The camelCase GET/POST /api/profile/weekly-recap[/generate] response
    shape. ai_state is passed in from compute_ai_state rather than
    recomputed here. ai_evidence_snapshot is internal and never exposed.
    """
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
        # .get(..., []): rows persisted before module performance existed
        # have no such key.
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
