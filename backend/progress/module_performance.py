"""
Deterministic module-level quiz-performance evidence for the Weekly
Learning Recap's AI insight layer.

Module (not "topic") is the proxy for technical area: the repo has no
Topic/Skill/Concept taxonomy, but MCQAttempt -> Lesson -> Module already
groups lessons under a human-authored title.

This module only produces facts -- it never decides what to tell the
student or calls the AI. It also can't identify weak individual
questions/concepts, since MCQAttempt only stores an aggregate score per
attempt.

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

# Thresholds are on DISTINCT LESSONS attempted at least once, all-time --
# not raw attempt count, so retaking one easy quiz repeatedly can't inflate
# "confidence." 1 -> insufficient, 2-3 -> limited, 4+ -> stronger.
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
    # Distinct lessons ever attempted in this module -- the evidence-strength driver.
    all_time_attempts: int
    # Best attempt per lesson, summed across the module -- mirrors the
    # leaderboard's Max(score)/Max(total) convention (views._compute_leaderboard_for_cohort).
    all_time_accuracy_pct: Optional[float]
    # Latest attempt per lesson, summed across the module -- kept separate
    # from all_time_accuracy_pct so a caller can see an improving vs
    # declining trajectory instead of one averaged number.
    all_time_latest_accuracy_pct: Optional[float]
    evidence_strength: str
    # Chronological earlier/recent split across every attempt in the module
    # -- not per-lesson best vs latest, which can't signal "improving" since
    # a peak is never below the attempt that set it. None below 2 attempts.
    # See _earlier_recent_split().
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
    Splits `sequence` (every (score, total) attempt in one module,
    chronological, oldest first) down the middle into earlier/recent
    accuracy -- the second half gets the extra item when odd. (None, None)
    if fewer than 2 attempts.
    """
    n = len(sequence)
    if n < 2:
        return None, None
    split = n // 2
    return _accuracy_pct(sequence[:split]), _accuracy_pct(sequence[split:])


def compute_module_performance(user, week_start: Optional[date] = None) -> List[ModulePerformance]:
    """
    One entry per module the user has ever attempted a quiz in. Each entry
    carries both this week's figures and all-time figures, so evidence
    strength reflects full history even in a quiet week.

    Exactly 2 queries: one grouped aggregate for the week window, one flat
    all-time fetch reduced to per-lesson best/latest in a single Python
    pass -- avoids a window-function subquery for "latest per lesson."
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
    # Raw material for _earlier_recent_split(): every attempt per module, in
    # fetch order, unlike best/latest_by_lesson which collapse to one
    # figure per lesson.
    attempts_by_module = defaultdict(list)

    for lesson_id, module_id, module_title, score, total in all_time_rows:
        module_titles[module_id] = module_title
        attempts_by_module[module_id].append((score, total))
        if lesson_id not in best_by_lesson:
            lessons_by_module[module_id].append(lesson_id)
            best_by_lesson[lesson_id] = (score, total)
        else:
            prev_score, prev_total = best_by_lesson[lesson_id]
            # Independent maxes, matching the leaderboard's Max(score)/Max(total) convention.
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

    # module_id as tiebreaker: two modules can share a title.
    results.sort(key=lambda mp: (mp.module_title, mp.module_id))
    return results


def identify_strongest_and_weakest(
    performances: List[ModulePerformance],
) -> Tuple[Optional[ModulePerformance], Optional[ModulePerformance]]:
    """
    Returns (strongest, weakest), conservative by design:
      * only LIMITED-or-better evidence is eligible
      * fewer than 2 eligible modules -> (None, None), nothing to compare
      * a genuine tie at either end -> that side is None rather than an
        arbitrary pick

    Doesn't judge whether "weakest" is worth surfacing to the student --
    that's an AI-layer/presentation call, not this function's job.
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
