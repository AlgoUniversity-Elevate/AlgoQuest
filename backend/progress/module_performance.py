"""Deterministic module-level quiz-performance evidence for the AI insight
layer. Module (not "topic") is the proxy for technical area, since the repo
has no Topic/Skill/Concept taxonomy."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from typing import List, Optional, Tuple

from django.db.models import Count, Sum

from .models import MCQAttempt
from .weekly_recap import get_week_bounds

EVIDENCE_INSUFFICIENT = 'insufficient'
EVIDENCE_LIMITED = 'limited'
EVIDENCE_STRONGER = 'stronger'

# Distinct lessons attempted, all-time: 1 -> insufficient, 2-3 -> limited, 4+ -> stronger.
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
    all_time_attempts: int
    all_time_accuracy_pct: Optional[float]
    all_time_latest_accuracy_pct: Optional[float]
    evidence_strength: str
    # Chronological earlier/recent split, not best-vs-latest — see _earlier_recent_split().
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
    """Splits chronological attempts down the middle into earlier/recent accuracy."""
    n = len(sequence)
    if n < 2:
        return None, None
    split = n // 2
    return _accuracy_pct(sequence[:split]), _accuracy_pct(sequence[split:])


def compute_module_performance(user, week_start: Optional[date] = None) -> List[ModulePerformance]:
    """One entry per module ever attempted, with both weekly and all-time figures."""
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
        .order_by('attempted_at')
    )

    module_titles = {}
    best_by_lesson = {}
    latest_by_lesson = {}
    lessons_by_module = defaultdict(list)
    attempts_by_module = defaultdict(list)

    for lesson_id, module_id, module_title, score, total in all_time_rows:
        module_titles[module_id] = module_title
        attempts_by_module[module_id].append((score, total))
        if lesson_id not in best_by_lesson:
            lessons_by_module[module_id].append(lesson_id)
            best_by_lesson[lesson_id] = (score, total)
        else:
            prev_score, prev_total = best_by_lesson[lesson_id]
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

    results.sort(key=lambda mp: (mp.module_title, mp.module_id))
    return results


def identify_strongest_and_weakest(
    performances: List[ModulePerformance],
) -> Tuple[Optional[ModulePerformance], Optional[ModulePerformance]]:
    """(strongest, weakest); None if fewer than 2 eligible or a genuine tie."""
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
