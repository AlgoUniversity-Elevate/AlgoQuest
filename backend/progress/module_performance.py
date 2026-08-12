"""
Deterministic module-level quiz-performance evidence for the Weekly Learning
Recap's future technical-insight layer.

Why "module", not "topic": the repo has no Topic/Skill/Concept taxonomy
anywhere (see the read-only audit) — no field on Module, Lesson, or MCQ
classifies technical subject matter. What DOES exist is a real FK chain,
MCQAttempt -> Lesson -> Module, and Module already groups a cohesive set of
lessons under one human-authored title (plausibly "Graphs", "Dynamic
Programming", etc., though this module makes no attempt to verify that —
see module_title below). Module is therefore used as the practical proxy
for "technical area" without inventing a new taxonomy, per instruction.

What this module does NOT do, on purpose:
  * It does not identify specific weak *questions* or *concepts* —
    MCQAttempt stores an aggregate score/total per attempt, not which
    individual questions were answered, so that evidence does not exist in
    the schema today (see the audit).
  * It does not decide what to tell the student, or call the AI. It only
    produces facts a later interpretation layer can safely consume — or
    safely decline to use, when evidence is thin.

Entry points:
  compute_module_performance(user, week_start=None) -> list[ModulePerformance]
  identify_strongest_and_weakest(performances) -> (ModulePerformance | None,
                                                     ModulePerformance | None)
"""
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from typing import List, Optional, Tuple

from django.db.models import Count, Sum

from .models import MCQAttempt
from .weekly_recap import get_week_bounds

# Evidence-strength labels. Deliberately not a Django TextChoices (these
# dataclasses aren't model fields, matching the plain-string convention
# weekly_recap.py already uses for achievement ids).
EVIDENCE_INSUFFICIENT = 'insufficient'
EVIDENCE_LIMITED = 'limited'
EVIDENCE_STRONGER = 'stronger'

# Thresholds are on DISTINCT LESSONS attempted at least once, all-time — not
# raw attempt-row count. That's a deliberate choice: counting raw rows would
# let a student inflate their own "confidence" by retaking one easy quiz
# five times, which is one piece of evidence, not five. A distinct lesson is
# a genuinely separate quiz, so it's a fairer unit of "how much evidence do
# we actually have about this module."
#
# Starting points as given, kept as named constants so they're easy to
# revisit: 1 -> insufficient, 2-3 -> limited, 4+ -> stronger.
MIN_LESSONS_FOR_LIMITED_EVIDENCE = 2
MIN_LESSONS_FOR_STRONGER_EVIDENCE = 4


def _evidence_strength(distinct_lessons_attempted: int) -> str:
    if distinct_lessons_attempted >= MIN_LESSONS_FOR_STRONGER_EVIDENCE:
        return EVIDENCE_STRONGER
    if distinct_lessons_attempted >= MIN_LESSONS_FOR_LIMITED_EVIDENCE:
        return EVIDENCE_LIMITED
    return EVIDENCE_INSUFFICIENT


@dataclass(frozen=True)
class ModulePerformance:
    module_id: int
    module_title: str
    weekly_attempts: int
    weekly_accuracy_pct: Optional[float]
    # Distinct lessons (within this module) the user has ever attempted a
    # quiz for at least once — the evidence-strength driver, see above.
    all_time_attempts: int
    # Best attempt per lesson, summed across the module's lessons — mirrors
    # the existing leaderboard convention exactly (progress/views.py
    # _compute_leaderboard_for_cohort: independent Max(score)/Max(total) per
    # (user, lesson), not necessarily from the same attempt). This is the
    # "peak demonstrated ability" figure.
    all_time_accuracy_pct: Optional[float]
    # Most recent attempt per lesson, summed across the module's lessons —
    # the "current standing" figure. Exposed separately from the above
    # rather than averaged together, so a caller can see an improving
    # trajectory (best == latest, both high) or a declining one (latest
    # well below best) without this layer collapsing them into one
    # misleading number.
    all_time_latest_accuracy_pct: Optional[float]
    evidence_strength: str
    # Chronological trend basis, added as a follow-up correction: this is
    # NOT the same comparison as all_time_accuracy_pct (a per-lesson BEST,
    # i.e. a peak) vs all_time_latest_accuracy_pct (per-lesson LATEST) —
    # that pair can't reliably signal "improving," since a peak is by
    # definition never below the latest attempt that set it. These two
    # fields instead take every attempt in the module, across all its
    # lessons, in actual chronological order, and split that sequence into
    # an earlier half and a recent half — a genuine "were they doing better
    # before, or now" comparison. Both None when fewer than 2 attempts
    # exist anywhere in the module. See _earlier_recent_split() below.
    earlier_accuracy_pct: Optional[float]
    recent_accuracy_pct: Optional[float]

    def as_dict(self) -> dict:
        return {
            'module_id': self.module_id,
            'module_title': self.module_title,
            'weekly_attempts': self.weekly_attempts,
            'weekly_accuracy_pct': self.weekly_accuracy_pct,
            'all_time_attempts': self.all_time_attempts,
            'all_time_accuracy_pct': self.all_time_accuracy_pct,
            'all_time_latest_accuracy_pct': self.all_time_latest_accuracy_pct,
            'evidence_strength': self.evidence_strength,
            'earlier_accuracy_pct': self.earlier_accuracy_pct,
            'recent_accuracy_pct': self.recent_accuracy_pct,
        }


def _accuracy_pct(rows) -> Optional[float]:
    total_score = sum(score for score, _ in rows)
    total_total = sum(total for _, total in rows)
    return round(total_score / total_total * 100, 1) if total_total > 0 else None


def _earlier_recent_split(sequence: List[Tuple[int, int]]) -> Tuple[Optional[float], Optional[float]]:
    """
    `sequence` is every (score, total) attempt in one module, across all its
    lessons, in chronological order (oldest first). Splits it down the
    middle — the first half is "earlier," the second half (which gets the
    extra item when the count is odd) is "recent" — and returns each half's
    combined accuracy. Requires at least 2 attempts; with 0 or 1, there is
    nothing to compare, so both results are None.

    Worked example matching the brief: attempts scoring 40%, 60%, 80% (in
    that order) split into earlier=[40%] and recent=[60%, 80% combined =
    70%] — a +30 point gap, correctly signaling improvement. Attempts
    scoring 90%, 75%, 60% split into earlier=[90%] and recent=[75%, 60%
    combined = 67.5%] — a -22.5 point gap, correctly signaling decline.
    """
    n = len(sequence)
    if n < 2:
        return None, None
    split = n // 2
    return _accuracy_pct(sequence[:split]), _accuracy_pct(sequence[split:])


def compute_module_performance(user, week_start: Optional[date] = None) -> List[ModulePerformance]:
    """
    One entry per module the user has EVER attempted at least one quiz in
    (modules with zero all-time attempts are simply absent — there is
    nothing to report). Each entry carries both this week's figures and
    all-time figures, so evidence strength is judged on the user's full
    history even when viewing a week that itself had little or no activity
    in that module — "historical evidence should increase confidence."

    Exactly 2 queries, regardless of how many modules/lessons/attempts
    exist: one grouped aggregate for the week window, one flat all-time
    fetch that a single Python pass turns into per-lesson best/latest
    figures (see the loop below for why this isn't a third query — Django
    has no simple "value from the max-date row" aggregate without window
    functions, and the alternative, one Max() query, would still need a
    second query for "most recent," so a single ordered fetch is both
    fewer queries and simpler than a window-function subquery).
    """
    _, _, range_start, range_end = get_week_bounds(week_start)

    weekly_by_module = {
        row['lesson__module_id']: row
        for row in (
            MCQAttempt.objects
            .filter(user=user, attempted_at__gte=range_start, attempted_at__lt=range_end)
            .values('lesson__module_id')
            .annotate(attempts=Count('id'), score_sum=Sum('score'), total_sum=Sum('total'))
        )
    }

    all_time_rows = (
        MCQAttempt.objects
        .filter(user=user)
        .values_list('lesson_id', 'lesson__module_id', 'lesson__module__title', 'score', 'total')
        .order_by('attempted_at')  # ascending: the last row seen per lesson is the latest attempt
    )

    module_titles = {}
    best_by_lesson = {}
    latest_by_lesson = {}
    lessons_by_module = defaultdict(list)
    # Every attempt in a module, across all its lessons, in the same
    # chronological order all_time_rows was fetched in — the raw material
    # for _earlier_recent_split(). This is a genuine attempt-by-attempt
    # history (retakes included), unlike best_by_lesson/latest_by_lesson
    # which deliberately collapse to one figure per lesson.
    attempts_by_module = defaultdict(list)

    for lesson_id, module_id, module_title, score, total in all_time_rows:
        module_titles[module_id] = module_title
        attempts_by_module[module_id].append((score, total))
        if lesson_id not in best_by_lesson:
            lessons_by_module[module_id].append(lesson_id)
            best_by_lesson[lesson_id] = (score, total)
        else:
            prev_score, prev_total = best_by_lesson[lesson_id]
            # Independent maxes — deliberately matches the leaderboard's
            # Max('score')/Max('total') convention, not "the row with the
            # single highest score."
            best_by_lesson[lesson_id] = (max(prev_score, score), max(prev_total, total))
        latest_by_lesson[lesson_id] = (score, total)

    results = []
    for module_id, lesson_ids in lessons_by_module.items():
        best_score_sum = sum(best_by_lesson[lid][0] for lid in lesson_ids)
        best_total_sum = sum(best_by_lesson[lid][1] for lid in lesson_ids)
        latest_score_sum = sum(latest_by_lesson[lid][0] for lid in lesson_ids)
        latest_total_sum = sum(latest_by_lesson[lid][1] for lid in lesson_ids)

        weekly_row = weekly_by_module.get(module_id)
        weekly_attempts = weekly_row['attempts'] if weekly_row else 0
        weekly_score_sum = weekly_row['score_sum'] if weekly_row else 0
        weekly_total_sum = weekly_row['total_sum'] if weekly_row else 0

        distinct_lessons = len(lesson_ids)
        earlier_pct, recent_pct = _earlier_recent_split(attempts_by_module[module_id])

        results.append(ModulePerformance(
            module_id=module_id,
            module_title=module_titles[module_id],
            weekly_attempts=weekly_attempts,
            weekly_accuracy_pct=(
                round(weekly_score_sum / weekly_total_sum * 100, 1) if weekly_total_sum > 0 else None
            ),
            all_time_attempts=distinct_lessons,
            all_time_accuracy_pct=(
                round(best_score_sum / best_total_sum * 100, 1) if best_total_sum > 0 else None
            ),
            all_time_latest_accuracy_pct=(
                round(latest_score_sum / latest_total_sum * 100, 1) if latest_total_sum > 0 else None
            ),
            evidence_strength=_evidence_strength(distinct_lessons),
            earlier_accuracy_pct=earlier_pct,
            recent_accuracy_pct=recent_pct,
        ))

    # module_id as a tiebreaker, not just title — two modules can share a
    # title (edge case), and identity must never rely on title alone.
    results.sort(key=lambda mp: (mp.module_title, mp.module_id))
    return results


def identify_strongest_and_weakest(
    performances: List[ModulePerformance],
) -> Tuple[Optional[ModulePerformance], Optional[ModulePerformance]]:
    """
    Returns (strongest, weakest), each a ModulePerformance or None.

    Deliberately conservative:
      * Only modules with LIMITED-or-better evidence are eligible at all —
        a module with just one attempt can never be named either.
      * Fewer than two eligible modules -> (None, None). A single
        qualifying module has nothing to be "strongest" or "weakest"
        relative to; naming it either would imply a comparison that never
        happened.
      * A genuine tie at the top (or bottom) -> that side is None rather
        than arbitrarily picking one candidate.

    This function does not decide whether "weakest" is worth mentioning at
    all (e.g. a relatively-lowest module that's still at 90% is real,
    evidence-backed information — whether to frame that as a "weakness" to
    the student is an interpretation/presentation call for the AI layer in
    a later phase, not something this function should suppress).
    """
    qualifying = [
        mp for mp in performances
        if mp.evidence_strength != EVIDENCE_INSUFFICIENT and mp.all_time_accuracy_pct is not None
    ]
    if len(qualifying) < 2:
        return None, None

    best_pct = max(mp.all_time_accuracy_pct for mp in qualifying)
    worst_pct = min(mp.all_time_accuracy_pct for mp in qualifying)

    strongest_candidates = [mp for mp in qualifying if mp.all_time_accuracy_pct == best_pct]
    weakest_candidates = [mp for mp in qualifying if mp.all_time_accuracy_pct == worst_pct]

    strongest = strongest_candidates[0] if len(strongest_candidates) == 1 else None
    weakest = weakest_candidates[0] if len(weakest_candidates) == 1 else None
    return strongest, weakest
