"""
Deterministic "has the current week's AI-relevant evidence changed enough
to matter" comparator.

This is the only place that decides whether a current-week GENERATED
insight has gone stale, and it decides that purely by re-running Phase
5A/5B's own existing evidence semantics against two points in time — it
never invents a new numeric threshold, and it never hashes the evidence (a
hash can prove *something* changed but not whether it mattered).

See progress.weekly_recap_store: ai_evidence_snapshot is captured at the
moment a generation succeeds (the "old" side here); the "new" side is
always freshly computed on every read of the current week.
"""
from typing import List, Optional, Sequence

from .ai_learning_coach import _trend_label
from .module_performance import EVIDENCE_INSUFFICIENT, ModulePerformance, identify_strongest_and_weakest


def _reconstruct(snapshot: Sequence[dict]) -> List[ModulePerformance]:
    """
    Rebuilds real ModulePerformance objects from a persisted
    ai_evidence_snapshot (the exact ModulePerformance.as_dict() shape) so
    the *same* module_performance.identify_strongest_and_weakest() can be
    run against "evidence as it stood at last generation" with zero
    duplicated selection logic.
    """
    return [ModulePerformance(**row) for row in snapshot]


def evidence_changed_meaningfully(
    old_snapshot: Optional[Sequence[dict]],
    new_module_performance: Sequence[ModulePerformance],
) -> bool:
    """
    True if `new_module_performance` (freshly computed for the current
    week) differs from `old_snapshot` (captured at the last successful AI
    generation) in any way the AI's own system prompt is instructed to care
    about:

      1 & 3. a module's evidence_strength transitions (insufficient <->
             limited <-> stronger) — including a module with no prior
             evidence at all now clearing at least "limited"
      2.     a module's trend label (ai_learning_coach._trend_label, reused
             verbatim — same TREND_GAP_THRESHOLD_PCT, no second threshold)
             flips, once both sides have enough evidence to carry a trend
      4.     the deterministic strongest/weakest candidate
             (module_performance.identify_strongest_and_weakest, reused
             verbatim) changes identity

    A numeric wobble that doesn't cross any of these existing boundaries is,
    by the system's own definitions, not meaningful — deliberately not
    flagged.
    """
    old_modules = _reconstruct(old_snapshot or [])
    old_by_id = {mp.module_id: mp for mp in old_modules}

    # compute_module_performance always returns "every module ever
    # attempted", so the new evidence's module ids are guaranteed to be a
    # superset of the old snapshot's — evidence accumulates within a week,
    # it never disappears. A module absent from the old snapshot is treated
    # as having had EVIDENCE_INSUFFICIENT (the AI could not have said
    # anything about it either way), which folds "newly analyzable module"
    # into the same evidence_strength comparison as any other transition.
    for new_mp in new_module_performance:
        old_mp = old_by_id.get(new_mp.module_id)
        old_strength = old_mp.evidence_strength if old_mp is not None else EVIDENCE_INSUFFICIENT

        if old_strength != new_mp.evidence_strength:
            return True

        if new_mp.evidence_strength == EVIDENCE_INSUFFICIENT:
            continue  # neither side has enough evidence to carry a trend

        # old_mp is guaranteed non-None here: old_strength == new_mp's
        # (non-insufficient) strength, and a None old_mp can only ever
        # produce EVIDENCE_INSUFFICIENT.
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
