"""
Persistence and generation lifecycle for the Weekly Learning Recap.

This module is the only place that decides WHEN to call the AI. Reading and
generating are deliberately split:

  get_or_compute_weekly_recap(user, week_start=None)
      Pure read/compute path. Always safe, never calls the AI gateway, never
      claims a generation. For the CURRENT week, deterministic metrics and
      module performance are always recomputed fresh -- the current week's
      learning data stays live even after an insight has been generated --
      and the row's `metrics` snapshot is kept in sync. For a HISTORICAL
      week, once a row exists it's returned exactly as it stands, frozen,
      no recompute -- the same stability guarantee historical weeks have
      always had.

  generate_weekly_recap_insight(user)
      The explicit, student-triggered action (see
      progress.views.generate_weekly_recap_view / POST
      /api/profile/weekly-recap/generate). ALWAYS targets the caller's
      current week -- there is no week_start parameter, so a historical
      week can never be targeted, by construction rather than a runtime
      check. Skips straight back to the caller (no AI call) if the current
      insight isn't actually stale; otherwise reuses the same
      _claim_for_generation compare-and-swap every other generation
      attempt shares -- first-time, retry-after-failure, and
      refresh-when-stale are all still exactly one mechanism, guaranteeing
      only one generation is ever in flight per (user, week). Only
      AI_RETRY_COOLDOWN's *reach* differs per status: a FAILED row is
      unconditionally reclaimable (an explicit "Try Again" is always
      honored immediately), while a stuck GENERATING row or a stale
      GENERATED row still require the cooldown to have passed -- see
      _claim_for_generation's docstring for exactly why.

serialize_recap(recap, ai_state) is still the camelCase API response shape;
compute_ai_state(ctx) is the small derived state
(no_insight/generating/current/stale/failed) that neither GET nor POST ever
persists -- see progress.weekly_recap_staleness for how "stale" is decided.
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

# How long a stuck-mid-request attempt (GENERATING, e.g. the process died)
# or a successful-but-now-stale insight (GENERATED) blocks the next claim.
# Long enough that an impatient click on "Refresh Insight" isn't hammered
# repeatedly; short enough that a student who hits a bad moment isn't
# locked out for the rest of the week.
#
# Deliberately NOT applied to FAILED: an explicit "Try Again" click is
# always allowed to attempt a fresh generation immediately, no matter how
# recently the previous attempt failed -- see _claim_for_generation. A
# first-ever generation (NOT_GENERATED) was never gated by this either.
AI_RETRY_COOLDOWN = timedelta(minutes=10)


class WeeklyRecapContext(NamedTuple):
    """
    Everything a caller needs after resolving/computing a week's recap.
    `metrics`/`module_performance` are None for a frozen historical week --
    nothing can ever use them there, since staleness and generation are
    both current-week-only, so recomputing them would be pure waste.
    """
    recap: WeeklyRecap
    is_current_week: bool
    metrics: Optional[WeeklyMetrics]
    module_performance: Optional[List[ModulePerformance]]


def _metrics_snapshot(metrics: WeeklyMetrics, module_performance: List[ModulePerformance]) -> dict:
    """
    The exact deterministic shape persisted to WeeklyRecap.metrics and
    returned by the public API — plain achievement ids only. Week
    start/end are deliberately NOT duplicated in here; the model's own
    week_start/week_end columns are the single source of truth for those.
    Human-readable achievement context is added separately, only for the AI
    prompt (see ai_learning_coach.build_ai_input) — never stored or exposed
    publicly, so the persisted/public schema doesn't shift with prompt copy.

    module_performance (progress.module_performance) is included as-is —
    module_title is captured at snapshot time, so a later module rename
    never changes an already-persisted (GENERATED) week's numbers, the same
    stability guarantee the rest of this snapshot already has. This is also
    exactly the shape ai_evidence_snapshot stores (see
    generate_weekly_recap_insight) -- one shape, reused for both purposes.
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
    Atomically flip ai_status to GENERATING iff this row is eligible for a
    (re)generation attempt right now:

      * never attempted (NOT_GENERATED), or
      * a previous attempt FAILED -- unconditionally reclaimable, no
        cooldown, no matter how recently it failed. An explicit "Try
        Again" click is always allowed to make a fresh attempt; the
        student was the one who asked for it, so there's nothing to
        protect them from here (concurrency is still guarded below).
      * stuck GENERATING (a process died mid-request) and older than
        AI_RETRY_COOLDOWN, or
      * GENERATED and older than AI_RETRY_COOLDOWN -- lets a stale
        current-week insight be reclaimed for a refresh. Callers are
        responsible for only reaching this function when regeneration is
        actually warranted (see generate_weekly_recap_insight, which
        checks compute_ai_state first and never calls this for a
        merely-"current" insight) -- this function's only job is the safe
        compare-and-swap, not the decision of whether regeneration is
        warranted.

    A single conditional UPDATE *is* the compare-and-swap: the WHERE clause
    is checked and applied atomically by the database, so under a race only
    one of two concurrent callers can ever match and flip the row — the
    loser's UPDATE matches zero rows once the winner's has committed, which
    is how this prevents duplicate AI generations without holding any lock
    (row or transaction) across the slow external AI call. This holds
    exactly as before for FAILED too: removing its cooldown only widens
    *when* a claim attempt is allowed to start, not whether the atomic
    UPDATE can still only ever be won once -- a second "Try Again" fired
    while the first is still mid-flight finds the row already GENERATING
    (not FAILED), so it simply fails to match and reports back the
    in-flight state instead of starting a second generation.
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

    # Historical week that's already been resolved at least once -> frozen,
    # exactly as before this phase. (A historical week with no row yet
    # still needs the one-time compute below to create it -- that's the
    # first and only time, not a "recompute of something that changed".)
    if not is_current and recap is not None:
        return WeeklyRecapContext(recap, is_current, None, None)

    fresh_metrics = compute_weekly_metrics(user, week_start=monday)
    fresh_module_performance = compute_module_performance(user, week_start=monday)
    snapshot = _metrics_snapshot(fresh_metrics, fresh_module_performance)

    # get_or_create wraps its create() in a transaction and, on a unique-
    # constraint race, catches the IntegrityError and re-fetches — the
    # standard, documented Django pattern for exactly this scenario, so two
    # concurrent first requests are guaranteed to end up sharing one row.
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
    Derived, never persisted — recomputed on every read from
    ctx.recap.ai_status plus (for the current week only) a fresh staleness
    comparison. 'stale' is only reachable when ctx.is_current_week: a
    historical GENERATED row is always 'current' — it's frozen, there is
    nothing left to compare it against.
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
    Explicit, student-triggered (re)generation — always the CURRENT week,
    by construction (no week_start parameter exists here at all, unlike
    get_or_compute_weekly_recap). See progress.views.generate_weekly_recap_view,
    the sole caller.

    A no-op (no AI call, no claim attempted) when the current insight isn't
    actually stale — the frontend shouldn't offer this action in that case
    at all, but the backend never trusts that and re-derives the same
    compute_ai_state a GET would have shown.

    Returns the same WeeklyRecapContext computed internally (rather than a
    bare WeeklyRecap) so the caller can derive the post-attempt aiState
    without a second, redundant metrics/module-performance computation —
    nothing meaningful changes in the few seconds an AI call takes, so
    re-using this same context is both cheaper and more consistent than
    recomputing.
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
    shape. `ai_state` is passed in (from compute_ai_state) rather than
    recomputed here, since deriving it needs module_performance context
    this function doesn't have and has no reason to recompute.
    ai_evidence_snapshot is deliberately never included — internal
    bookkeeping only (see the WeeklyRecap model docstring).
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
        # .get(..., []) — rows persisted before module performance existed
        # have no such key; treat them as "no evidence recorded" rather than
        # raising, so old GENERATED rows keep serializing correctly.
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
