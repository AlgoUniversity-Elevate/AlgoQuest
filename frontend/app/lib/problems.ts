// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import type { ProblemDifficulty, ProblemLanguage, ProblemVerdict } from "~/lib/api";

export const DIFFICULTY_META: Record<
  ProblemDifficulty,
  { label: string; className: string; barColor: string }
> = {
  easy: {
    label: "Easy",
    className: "text-emerald-400 bg-emerald-500/10 border-emerald-500/30",
    barColor: "bg-emerald-500",
  },
  medium: {
    label: "Medium",
    className: "text-amber-400 bg-amber-500/10 border-amber-500/30",
    barColor: "bg-amber-500",
  },
  hard: {
    label: "Hard",
    className: "text-rose-400 bg-rose-500/10 border-rose-500/30",
    barColor: "bg-rose-500",
  },
};

export const VERDICT_META: Record<
  ProblemVerdict,
  { label: string; shortLabel: string; className: string }
> = {
  PENDING: {
    label: "Judging",
    shortLabel: "PENDING",
    className: "text-zinc-300 bg-zinc-500/10 border-zinc-500/30",
  },
  AC: {
    label: "Accepted",
    shortLabel: "AC",
    className: "text-emerald-400 bg-emerald-500/10 border-emerald-500/30",
  },
  WA: {
    label: "Wrong Answer",
    shortLabel: "WA",
    className: "text-rose-400 bg-rose-500/10 border-rose-500/30",
  },
  TLE: {
    label: "Time Limit Exceeded",
    shortLabel: "TLE",
    className: "text-amber-400 bg-amber-500/10 border-amber-500/30",
  },
  RE: {
    label: "Runtime Error",
    shortLabel: "RE",
    className: "text-orange-400 bg-orange-500/10 border-orange-500/30",
  },
  CE: {
    label: "Compilation Error",
    shortLabel: "CE",
    className: "text-violet-400 bg-violet-500/10 border-violet-500/30",
  },
};

export const LANGUAGE_LABELS: Record<ProblemLanguage, string> = {
  python: "Python 3",
  cpp: "C++",
  java: "Java",
  javascript: "JavaScript",
};

export function formatRuntimeMs(ms: number | null | undefined): string {
  if (ms === null || ms === undefined) return "—";
  if (ms >= 1000) return `${(ms / 1000).toFixed(2)}s`;
  return `${ms} ms`;
}

export function formatSubmissionTime(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}
