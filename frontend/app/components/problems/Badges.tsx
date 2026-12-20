// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { CheckCircle2, Circle, MinusCircle } from "lucide-react";
import type { ProblemDifficulty, ProblemStatus, ProblemVerdict } from "~/lib/api";
import { DIFFICULTY_META, VERDICT_META } from "~/lib/problems";

export function DifficultyBadge({ difficulty }: { difficulty: ProblemDifficulty }) {
  const meta = DIFFICULTY_META[difficulty] ?? DIFFICULTY_META.easy;
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold border ${meta.className}`}
    >
      {meta.label}
    </span>
  );
}

export function VerdictBadge({
  verdict,
  compact = false,
}: {
  verdict: ProblemVerdict;
  compact?: boolean;
}) {
  const meta = VERDICT_META[verdict] ?? VERDICT_META.PENDING;
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded-md text-xs font-semibold border ${meta.className}`}
    >
      {compact ? meta.shortLabel : meta.label}
    </span>
  );
}

export function SolveStatusIcon({ status }: { status: ProblemStatus }) {
  if (status === "solved") {
    return (
      <span title="Solved" aria-label="Solved" className="inline-flex text-emerald-400">
        <CheckCircle2 className="w-4 h-4" />
      </span>
    );
  }
  if (status === "attempted") {
    return (
      <span title="Attempted" aria-label="Attempted" className="inline-flex text-amber-400">
        <MinusCircle className="w-4 h-4" />
      </span>
    );
  }
  return (
    <span title="Unsolved" aria-label="Unsolved" className="inline-flex text-muted/40">
      <Circle className="w-4 h-4" />
    </span>
  );
}
