// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { Flame, Shield, Sparkles, Zap } from "lucide-react";
import type { GamificationStats } from "~/lib/api";

interface LevelProgressCardProps {
  gamification: GamificationStats;
  currentStreak?: number;
  compact?: boolean;
}

export function LevelProgressCard({
  gamification,
  currentStreak,
  compact = false,
}: LevelProgressCardProps) {
  const levelSpan = Math.max(1, gamification.nextLevelXp - gamification.currentLevelXp);
  const progressPct = Math.min(100, Math.max(0, gamification.progressPercent));

  if (compact) {
    return (
      <div className="rounded-xl border border-border bg-surface-1 p-4 flex flex-col gap-3">
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="w-9 h-9 rounded-lg bg-primary/15 border border-primary/25 flex items-center justify-center shrink-0">
              <Zap className="w-4 h-4 text-primary" />
            </div>
            <div className="min-w-0">
              <p className="text-sm font-bold text-foreground truncate">
                Level {gamification.level} · {gamification.levelTitle}
              </p>
              <p className="text-xs text-muted tabular-nums">
                {gamification.totalXp.toLocaleString()} XP
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            {typeof currentStreak === "number" && (
              <span
                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-orange-500/10 border border-orange-500/20 text-xs font-semibold text-orange-400 tabular-nums"
                title="Current learning streak"
              >
                <Flame className="w-3.5 h-3.5" />
                {currentStreak}d
              </span>
            )}
            <span
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-sky-500/10 border border-sky-500/20 text-xs font-semibold text-sky-400 tabular-nums"
              title="Streak freeze tokens automatically protect your streak if you miss 1 day"
            >
              <Shield className="w-3.5 h-3.5" />
              {gamification.freezeTokens}/{gamification.maxFreezeTokens}
            </span>
          </div>
        </div>

        <div>
          <div className="flex items-center justify-between text-[11px] text-muted mb-1 tabular-nums">
            <span>
              {gamification.xpIntoLevel.toLocaleString()} / {levelSpan.toLocaleString()} XP
            </span>
            <span>
              {gamification.xpToNextLevel.toLocaleString()} XP to Level {gamification.level + 1}
            </span>
          </div>
          <div className="h-2 rounded-full bg-surface-2 overflow-hidden">
            <div
              className="h-full bg-primary rounded-full transition-all duration-500"
              style={{ width: `${progressPct}%` }}
            />
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="rounded-2xl border border-border bg-surface-1 p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="w-11 h-11 rounded-xl bg-primary/15 border border-primary/30 flex items-center justify-center shrink-0">
            <Sparkles className="w-5 h-5 text-primary" />
          </div>
          <div>
            <p className="text-[11px] font-bold uppercase tracking-wider text-muted">
              Level {gamification.level}
            </p>
            <h3 className="text-lg font-bold text-foreground leading-tight">
              {gamification.levelTitle}
            </h3>
          </div>
        </div>

        <div className="text-right">
          <p className="text-2xl font-black text-primary tabular-nums leading-none">
            {gamification.totalXp.toLocaleString()}
          </p>
          <p className="text-[11px] font-semibold uppercase tracking-wide text-muted mt-1">
            Total XP
          </p>
        </div>
      </div>

      <div>
        <div className="flex items-center justify-between text-xs text-muted mb-1.5 tabular-nums">
          <span>
            {gamification.xpIntoLevel.toLocaleString()} / {levelSpan.toLocaleString()} XP in level
          </span>
          <span className="font-medium text-foreground">
            {gamification.xpToNextLevel.toLocaleString()} XP to Level {gamification.level + 1}
          </span>
        </div>
        <div
          role="progressbar"
          aria-valuenow={Math.round(progressPct)}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-label="Level XP progress"
          className="h-2.5 rounded-full bg-surface-2 overflow-hidden"
        >
          <div
            className="h-full bg-gradient-to-r from-primary to-purple-500 rounded-full transition-all duration-500"
            style={{ width: `${progressPct}%` }}
          />
        </div>
      </div>

      <div className="flex items-center justify-between rounded-xl bg-surface-2/70 border border-border/60 px-3.5 py-2.5">
        <div className="flex items-center gap-2 min-w-0">
          <Shield className="w-4 h-4 text-sky-400 shrink-0" />
          <div className="min-w-0">
            <p className="text-xs font-semibold text-foreground">
              Streak Freeze Tokens
            </p>
            <p className="text-[11px] text-muted truncate">
              Auto-protects a 1-day gap · Earn +1 every 7-day streak
            </p>
          </div>
        </div>
        <span className="text-sm font-bold text-sky-400 tabular-nums shrink-0 ml-2">
          {gamification.freezeTokens} / {gamification.maxFreezeTokens}
        </span>
      </div>
    </div>
  );
}
