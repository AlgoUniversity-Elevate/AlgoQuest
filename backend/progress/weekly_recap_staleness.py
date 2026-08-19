"""Decides if a current-week GENERATED insight is stale, by re-running
evidence_strength/trend/strongest-weakest checks against the old snapshot."""
from typing import List, Optional, Sequence

from .ai_learning_coach import _trend_label
from .module_performance import EVIDENCE_INSUFFICIENT, ModulePerformance, identify_strongest_and_weakest


def _reconstruct(snapshot: Sequence[dict]) -> List[ModulePerformance]:
    """Rebuilds ModulePerformance objects from a persisted snapshot."""
    return [ModulePerformance(**row) for row in snapshot]


def evidence_changed_meaningfully(
    old_snapshot: Optional[Sequence[dict]],
    new_module_performance: Sequence[ModulePerformance],
) -> bool:
    """True if evidence_strength, trend label, or strongest/weakest identity
    differs between old_snapshot and new_module_performance."""
    old_modules = _reconstruct(old_snapshot or [])
    old_by_id = {mp.module_id: mp for mp in old_modules}

    # missing old entry = insufficient evidence
    for new_mp in new_module_performance:
        old_mp = old_by_id.get(new_mp.module_id)
        old_strength = old_mp.evidence_strength if old_mp is not None else EVIDENCE_INSUFFICIENT

        if old_strength != new_mp.evidence_strength:
            return True

        if new_mp.evidence_strength == EVIDENCE_INSUFFICIENT:
            continue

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
