// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useEffect, useState } from "react";
import type { TranscriptEntry } from "~/lib/api";

export function formatTranscriptTime(seconds: number) {
  const total = Math.floor(Math.max(0, seconds));
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor(total / 60) % 60;
  const remainder = String(total % 60).padStart(2, "0");
  return hours ? `${hours}:${String(minutes).padStart(2, "0")}:${remainder}` : `${minutes}:${remainder}`;
}

export function activeTranscriptEntry(entries: TranscriptEntry[], time: number) {
  let active = -1;
  for (let index = 0; index < entries.length; index++) {
    const entry = entries[index];
    if (entry.start <= time && time < entry.end &&
        (active === -1 || entry.start >= entries[active].start)) {
      active = index;
    }
  }
  return active;
}

export function VideoTranscript({ entries, getCurrentTime, onSeek, status }: {
  entries: TranscriptEntry[];
  getCurrentTime: () => number;
  onSeek: (seconds: number) => void;
  status?: string;
}) {
  const [time, setTime] = useState(0);
  useEffect(() => {
    if (!entries.length) return;
    const update = () => setTime(getCurrentTime());
    update();
    const timer = window.setInterval(update, 250);
    return () => window.clearInterval(timer);
  }, [entries, getCurrentTime]);
  const active = activeTranscriptEntry(entries, time);
  return (
    <section aria-label="Video transcript" className="min-w-0 rounded-lg border border-border bg-surface-1 p-3">
      <h2 className="mb-2 text-sm font-semibold text-foreground">Transcript</h2>
      {entries.length ? (
        <ol className="max-h-72 space-y-1 overflow-y-auto lg:max-h-[min(28rem,55vh)]">
          {entries.map((entry, index) => (
            <li key={`${entry.start}-${index}`}>
              <button type="button" onClick={() => { onSeek(entry.start); setTime(entry.start); }}
                aria-current={index === active ? "true" : undefined}
                className={`flex w-full gap-3 rounded-md p-2 text-left text-sm ${index === active ? "bg-primary/15 text-foreground" : "text-muted hover:bg-surface-2"}`}>
                <span className="shrink-0 tabular-nums text-primary">{formatTranscriptTime(entry.start)}</span>
                <span>{entry.text}</span>
              </button>
            </li>
          ))}
        </ol>
      ) : (
        <p className="text-sm text-muted">{status === "pending" || status === "processing"
          ? "Transcript is being prepared." : "No transcript available for this video."}</p>
      )}
    </section>
  );
}
