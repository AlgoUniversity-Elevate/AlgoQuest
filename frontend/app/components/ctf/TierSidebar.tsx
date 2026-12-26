// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useState } from "react";
import { CheckCircle2, ChevronRight } from "lucide-react";
import type { CtfChallengeSummary } from "~/lib/api";
import { TIERS } from "~/lib/ctf";

/** Wargame ladder: challenges grouped by tier, with progress per tier. */
export function TierSidebar({ challenges, onSelect }: { challenges: CtfChallengeSummary[]; onSelect: (id: number) => void }) {
  const [open, setOpen] = useState<ReadonlySet<string>>(new Set());
  const solved = challenges.filter((c) => c.solved).length;

  function toggle(key: string) {
    setOpen((prev) => {
      const next = new Set(prev);
      if (!next.delete(key)) next.add(key);
      return next;
    });
  }

  return (
    <aside aria-label="Wargame tiers" className="rounded-xl border border-border bg-card p-3 h-fit lg:sticky lg:top-20 lg:max-h-[calc(100vh-6rem)] lg:overflow-y-auto">
      <div className="px-2 pb-3">
        <p className="text-sm font-semibold">Wargames</p>
        <p className="text-xs text-muted tabular-nums">{solved}/{challenges.length} solved</p>
        <div className="mt-2 h-1.5 rounded-full bg-surface-2 overflow-hidden">
          <div className="h-full bg-primary" style={{ width: challenges.length ? `${(solved / challenges.length) * 100}%` : 0 }} />
        </div>
      </div>
      <ul className="space-y-0.5">
        {TIERS.map((tier) => {
          const items = challenges.filter((c) => c.tier === tier.key);
          const expanded = open.has(tier.key) && items.length > 0;
          return (
            <li key={tier.key}>
              <button type="button" onClick={() => toggle(tier.key)} disabled={items.length === 0} aria-expanded={expanded} title={tier.description}
                className="w-full flex items-center gap-2 rounded-lg px-2 py-2 text-sm text-left hover:bg-surface-2 disabled:text-muted disabled:hover:bg-transparent">
                <ChevronRight className={`w-3.5 h-3.5 shrink-0 transition-transform ${expanded ? "rotate-90" : ""} ${items.length ? "" : "invisible"}`} />
                <span className="flex-1 font-medium">{tier.label}</span>
                <span className="text-xs text-muted tabular-nums">
                  {items.length ? `${items.filter((c) => c.solved).length}/${items.length}` : "Soon"}
                </span>
              </button>
              {expanded && (
                <ul className="ml-5 border-l border-border pl-2 max-h-72 overflow-y-auto">
                  {items.map((c) => (
                    <li key={c.id}>
                      <button type="button" onClick={() => onSelect(c.id)}
                        className="w-full flex items-center gap-1.5 rounded px-2 py-1 text-xs text-left text-muted hover:text-foreground hover:bg-surface-2">
                        <span className="flex-1">{c.title}</span>
                        {c.solved && <CheckCircle2 className="w-3.5 h-3.5 shrink-0 text-green-400" aria-label="Solved" />}
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </li>
          );
        })}
      </ul>
    </aside>
  );
}
