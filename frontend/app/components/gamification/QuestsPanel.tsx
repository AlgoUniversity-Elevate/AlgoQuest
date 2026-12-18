// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Gift, Loader2, Shield, Sparkles, Target } from "lucide-react";
import { api, type ClaimQuestResponse, type QuestItem, type QuestsResponse } from "~/lib/api";
import { useToast } from "~/lib/toast";

interface QuestsPanelProps {
  onRewardClaimed?: (res: ClaimQuestResponse) => void;
}

function QuestRow({
  quest,
  claimingId,
  onClaim,
}: {
  quest: QuestItem;
  claimingId: number | null;
  onClaim: (quest: QuestItem) => void;
}) {
  const pct = Math.min(100, Math.round((quest.progressValue / Math.max(1, quest.targetValue)) * 100));
  const isClaiming = claimingId === quest.id;

  return (
    <div className="rounded-xl border border-border bg-surface-2/50 p-3.5 space-y-2.5">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <h4 className="text-sm font-semibold text-foreground">{quest.title}</h4>
            {quest.isClaimed && (
              <span className="inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-full bg-green-500/15 text-green-400">
                <CheckCircle2 className="w-3 h-3" />
                Claimed
              </span>
            )}
          </div>
          {quest.description && (
            <p className="text-xs text-muted mt-0.5">{quest.description}</p>
          )}
        </div>

        <div className="flex items-center gap-1.5 shrink-0">
          <span className="text-xs font-bold px-2 py-0.5 rounded-full bg-primary/15 text-primary tabular-nums">
            +{quest.xpReward} XP
          </span>
          {quest.freezeTokenReward > 0 && (
            <span className="inline-flex items-center gap-1 text-xs font-bold px-2 py-0.5 rounded-full bg-sky-500/15 text-sky-400 tabular-nums">
              <Shield className="w-3 h-3" />+{quest.freezeTokenReward}
            </span>
          )}
        </div>
      </div>

      <div className="flex items-center gap-3">
        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between text-[11px] text-muted mb-1 tabular-nums">
            <span>
              {quest.progressValue} / {quest.targetValue}
            </span>
            <span>{pct}%</span>
          </div>
          <div className="h-1.5 rounded-full bg-surface-3 overflow-hidden">
            <div
              className={`h-full rounded-full transition-all duration-300 ${
                quest.isCompleted ? "bg-green-500" : "bg-primary"
              }`}
              style={{ width: `${pct}%` }}
            />
          </div>
        </div>

        {quest.canClaim && (
          <button
            type="button"
            disabled={isClaiming}
            onClick={() => onClaim(quest)}
            className="shrink-0 inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-primary hover:bg-primary/90 text-white text-xs font-semibold transition-colors disabled:opacity-60"
          >
            {isClaiming ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <Gift className="w-3.5 h-3.5" />
            )}
            {isClaiming ? "Claiming..." : "Claim"}
          </button>
        )}
      </div>
    </div>
  );
}

export function QuestsPanel({ onRewardClaimed }: QuestsPanelProps) {
  const toast = useToast();
  const [data, setData] = useState<QuestsResponse | null>(null);
  const [tab, setTab] = useState<"daily" | "weekly">("daily");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [claimingId, setClaimingId] = useState<number | null>(null);

  const loadQuests = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await api.getQuests();
      setData(res);
      if (res.daily.length === 0 && res.weekly.length > 0) {
        setTab("weekly");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load quests");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadQuests();
  }, [loadQuests]);

  const handleClaim = async (quest: QuestItem) => {
    if (claimingId !== null) return;
    setClaimingId(quest.id);
    try {
      const res = await api.claimQuest(quest.id);
      setData((prev) => {
        if (!prev) return prev;
        const updateList = (list: QuestItem[]) =>
          list.map((q) => (q.id === quest.id ? res.quest : q));
        return {
          ...prev,
          daily: updateList(prev.daily),
          weekly: updateList(prev.weekly),
        };
      });
      const extras = [
        res.freezeTokensGranted > 0 ? `+${res.freezeTokensGranted} Streak Freeze` : null,
        res.leveledUp ? `Level ${res.level} unlocked!` : null,
      ].filter(Boolean);
      toast.success(
        `Claimed +${res.xpAwarded} XP${extras.length ? ` (${extras.join(" · ")})` : ""}`
      );
      onRewardClaimed?.(res);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not claim reward");
      loadQuests();
    } finally {
      setClaimingId(null);
    }
  };

  const activeList = data ? (tab === "daily" ? data.daily : data.weekly) : [];

  return (
    <div className="rounded-2xl border border-border bg-surface-1 p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Target className="w-5 h-5 text-primary" />
          <h3 className="text-base font-bold text-foreground">Quests</h3>
        </div>

        <div className="flex gap-1 bg-surface-2 border border-border rounded-lg p-0.5">
          {(["daily", "weekly"] as const).map((period) => {
            const count = data ? data[period].length : 0;
            const claimable = data
              ? data[period].filter((q) => q.canClaim).length
              : 0;
            return (
              <button
                key={period}
                type="button"
                onClick={() => setTab(period)}
                className={`px-3 py-1 rounded-md text-xs font-semibold capitalize transition-colors flex items-center gap-1.5 ${
                  tab === period
                    ? "bg-surface-1 text-foreground shadow-xs"
                    : "text-muted hover:text-foreground"
                }`}
              >
                {period}
                {count > 0 && (
                  <span className="text-[10px] text-muted tabular-nums">({count})</span>
                )}
                {claimable > 0 && (
                  <span className="w-2 h-2 rounded-full bg-primary" aria-hidden="true" />
                )}
              </button>
            );
          })}
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-8 text-muted text-sm gap-2">
          <Loader2 className="w-4 h-4 animate-spin" />
          Loading quests...
        </div>
      ) : error ? (
        <div className="rounded-xl border border-red-500/20 bg-red-500/5 p-4 text-center space-y-2">
          <p className="text-xs text-red-400">{error}</p>
          <button
            type="button"
            onClick={loadQuests}
            className="px-3 py-1.5 rounded-lg bg-surface-2 border border-border text-xs font-semibold text-foreground hover:bg-surface-3 transition-colors"
          >
            Try Again
          </button>
        </div>
      ) : activeList.length === 0 ? (
        <div className="rounded-xl border border-dashed border-border/70 p-6 text-center">
          <Sparkles className="w-6 h-6 text-muted mx-auto mb-2" />
          <p className="text-sm font-medium text-foreground">No {tab} quests active</p>
          <p className="text-xs text-muted mt-1">
            Check back soon for new challenges and XP rewards.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {activeList.map((quest) => (
            <QuestRow
              key={quest.id}
              quest={quest}
              claimingId={claimingId}
              onClaim={handleClaim}
            />
          ))}
        </div>
      )}
    </div>
  );
}
