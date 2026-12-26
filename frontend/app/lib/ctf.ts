// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import type { CtfCategory, CtfDifficulty, CtfPhase, CtfTier } from "~/lib/api";

export const CATEGORY_META: Record<CtfCategory, { label: string; color: string }> = {
  web: { label: "Web", color: "text-sky-400 bg-sky-400/10 border-sky-400/30" },
  crypto: { label: "Crypto", color: "text-violet-400 bg-violet-400/10 border-violet-400/30" },
  pwn: { label: "Pwn", color: "text-red-400 bg-red-400/10 border-red-400/30" },
  rev: { label: "Reverse", color: "text-orange-400 bg-orange-400/10 border-orange-400/30" },
  forensics: { label: "Forensics", color: "text-emerald-400 bg-emerald-400/10 border-emerald-400/30" },
  stego: { label: "Stego", color: "text-pink-400 bg-pink-400/10 border-pink-400/30" },
  osint: { label: "OSINT", color: "text-teal-400 bg-teal-400/10 border-teal-400/30" },
  misc: { label: "Misc", color: "text-zinc-300 bg-zinc-400/10 border-zinc-400/30" },
  dsa: { label: "Algorithms", color: "text-amber-400 bg-amber-400/10 border-amber-400/30" },
};

export const DIFFICULTY_META: Record<CtfDifficulty, { label: string; color: string }> = {
  easy: { label: "Easy", color: "text-green-400" },
  medium: { label: "Medium", color: "text-yellow-400" },
  hard: { label: "Hard", color: "text-orange-400" },
  insane: { label: "Insane", color: "text-red-400" },
};

export const PHASE_META: Record<CtfPhase, { label: string; color: string }> = {
  live: { label: "Live", color: "text-green-400 bg-green-400/10 border-green-400/30" },
  upcoming: { label: "Upcoming", color: "text-sky-400 bg-sky-400/10 border-sky-400/30" },
  ended: { label: "Ended", color: "text-zinc-400 bg-zinc-400/10 border-zinc-400/30" },
};

/** "2d 4h", "3h 12m", "5m 10s" – coarse countdown text. */
export function formatCountdown(ms: number): string {
  if (ms <= 0) return "0s";
  const s = Math.floor(ms / 1000);
  const d = Math.floor(s / 86400);
  const h = Math.floor((s % 86400) / 3600);
  const m = Math.floor((s % 3600) / 60);
  if (d > 0) return `${d}d ${h}h`;
  if (h > 0) return `${h}h ${m}m`;
  return `${m}m ${s % 60}s`;
}

export function formatDateTime(iso: string | null): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}

export const TIERS: { key: CtfTier; label: string; description: string }[] = [
  { key: "noob", label: "Noob", description: "Fundamentals, single-step solves, no prior security knowledge needed" },
  { key: "script-kiddie", label: "Script Kiddie", description: "Core concepts, basic tools, guided problem solving" },
  { key: "hacker", label: "Hacker", description: "Real tools, multi-step thinking, independent exploitation" },
  { key: "pro-hacker", label: "Pro Hacker", description: "Competition-grade, chained exploits, creative approaches" },
  { key: "elite-hacker", label: "Elite Hacker", description: "Multi-category chains, advanced techniques, open-ended" },
  { key: "guru", label: "Guru", description: "The final boss, only the best survive" },
  { key: "omniscient", label: "Omniscient", description: "You see everything, you know everything" },
];
