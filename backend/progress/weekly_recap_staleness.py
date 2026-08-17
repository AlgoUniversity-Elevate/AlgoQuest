"""
Decides whether a current-week GENERATED insight has gone stale, by
re-running the existing evidence semantics (module_performance,
ai_learning_coach) against two points in time -- no new threshold, no
hashing (a hash proves something changed, not whether it mattered).

ai_evidence_snapshot (progress.weekly_recap_store) is the "old" side,
captured when a generation last succeeded; the "new" side is always
freshly computed on every read of the current week.
"""
from typing import List, Optional, Sequence

from .ai_learning_coach import _trend_label
from .module_performance import EVIDENCE_INSUFFICIENT, ModulePerformance, identify_strongest_and_weakest


def _reconstruct(snapshot: Sequence[dict]) -> List[ModulePerformance]:
    """Rebuilds ModulePerformance objects from a persisted snapshot so
    identify_strongest_and_weakest() can run against it directly."""
    return [ModulePerformance(**row) for row in snapshot]


def evidence_changed_meaningfully(
    old_snapshot: Optional[Sequence[dict]],
    new_module_performance: Sequence[ModulePerformance],
) -> bool:
    """
    True if `new_module_performance` differs from `old_snapshot` in any way
    the AI's system prompt is instructed to care about:

      1. a module's evidence_strength transitions (insufficient <-> limited
         <-> stronger) — including a module with no prior evidence now
         clearing at least "limited"
      2. a module's trend label (ai_learning_coach._trend_label, same
         TREND_GAP_THRESHOLD_PCT) flips
      3. the strongest/weakest candidate (identify_strongest_and_weakest)
         changes identity

    A wobble that doesn't cross one of these boundaries isn't meaningful.
    """
    old_modules = _reconstruct(old_snapshot or [])
    old_by_id = {mp.module_id: mp for mp in old_modules}

    # Evidence only accumulates within a week, so new module ids are always
    # a superset of old. A module absent from the old snapshot is treated as
    # EVIDENCE_INSUFFICIENT, folding "newly analyzable" into the same
    # evidence_strength check below.
    for new_mp in new_module_performance:
        old_mp = old_by_id.get(new_mp.module_id)
        old_strength = old_mp.evidence_strength if old_mp is not None else EVIDENCE_INSUFFICIENT

        if old_strength != new_mp.evidence_strength:
            return True

        if new_mp.evidence_strength == EVIDENCE_INSUFFICIENT:
            continue  # neither side has enough evidence to carry a trend

        # old_mp can't be None here: old_strength matches new_mp's
        # non-insufficient strength, and a None old_mp only ever yields
        # EVIDENCE_INSUFFICIENT.
        old_trend = _trend_label(old_mp.earlier_accuracy_pct, old_mp.recent_accuracy_pct)
        new_trend = _trend_label(new_mp.earlier_accuracy_pct, new_mp.recent_accuracy_pct)
        if old_trend != new_trend:
            return True

    old_strongest, old_weakest = identify_strongest_and_weakest(old_modules)
    new_strongest, new_weakest = identify_strongest_and_weakest(list(new_module_performance))
    old_ids = (
        old_strongest.module_id if old_strongest else None,
        old_weakest.module_id if old_weakest else None,
    )
    new_ids = (
        new_strongest.module_id if new_strongest else None,
        new_weakest.module_id if new_weakest else None,
    )
    if old_ids != new_ids:
        return True

    return False
