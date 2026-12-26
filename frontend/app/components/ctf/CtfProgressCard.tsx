// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useEffect, useState } from "react";
import { Link } from "react-router";
import { Award, Flag } from "lucide-react";
import { api, type CtfProgress } from "~/lib/api";

/** CTF summary for the dashboard and profile. Renders nothing if the CTF service is unavailable. */
export function CtfProgressCard({ className = "" }: { className?: string }) {
  const [progress, setProgress] = useState<CtfProgress | null>(null);

  useEffect(() => {
    let cancelled = false;
    api.getCtfProgress().then((p) => { if (!cancelled && p?.badges) setProgress(p); }).catch(() => {});
    return () => { cancelled = true; };
  }, []);

  if (!progress) return null;
  return (
    <section aria-label="CTF progress" className={`rounded-xl border border-border bg-surface-1 p-5 ${className}`}>
      <div className="flex items-center justify-between gap-3 mb-3">
        <h2 className="text-base font-semibold text-foreground inline-flex items-center gap-2"><Flag className="w-4 h-4 text-primary" /> Capture the Flag</h2>
        <Link to="/ctf" className="text-sm text-primary hover:underline">{progress.solved ? "Keep hacking" : "Start hacking"}</Link>
      </div>
      <p className="text-sm text-muted tabular-nums">
        <span className="text-foreground font-semibold">{progress.score}</span> points · {progress.solved} solved · {progress.first_bloods} first blood{progress.first_bloods === 1 ? "" : "s"}
      </p>
      {progress.badges.length > 0 && (
        <ul className="flex flex-wrap gap-2 mt-3">
          {progress.badges.map((b) => (
            <li key={b.id} className="inline-flex items-center gap-1 text-xs px-2 py-1 rounded-full bg-primary/10 text-primary"><Award className="w-3 h-3" />{b.label}</li>
          ))}
        </ul>
      )}
      {progress.recent.length > 0 && (
        <p className="text-xs text-muted mt-3">Latest: {progress.recent.slice(0, 3).map((r) => r.title).join(", ")}</p>
      )}
    </section>
  );
}
