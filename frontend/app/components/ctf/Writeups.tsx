// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useState } from "react";
import { Button } from "~/components/ui";
import { api, ApiError, type CtfWriteups } from "~/lib/api";
import { useToast } from "~/lib/toast";
import { Markdown } from "./Markdown";

const MIN_LENGTH = 50;

/** Loaded only when opened. The service decides who may read or write. */
export function Writeups({ slug, challengeId }: { slug: string; challengeId: number }) {
  const toast = useToast();
  const [data, setData] = useState<CtfWriteups | null>(null);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);

  async function load() {
    try {
      const r = await api.getCtfWriteups(slug, challengeId);
      setData(r);
      setDraft(r.mine?.content ?? "");
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : "Could not load writeups");
    }
  }

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      setData(await api.saveCtfWriteup(slug, challengeId, draft.trim()));
      toast.success("Sent for review");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Could not save");
    } finally {
      setBusy(false);
    }
  }

  if (!data) {
    return <button type="button" onClick={load} className="text-sm text-primary hover:underline">Writeups</button>;
  }
  return (
    <section className="space-y-3 border-t border-border pt-4">
      <h3 className="text-sm font-semibold">Writeups</h3>
      {!data.can_read && <p className="text-xs text-muted">Other players' writeups appear after the event ends.</p>}
      {data.can_read && data.writeups.length === 0 && <p className="text-xs text-muted">No published writeups yet.</p>}
      {data.writeups.map((w) => (
        <article key={w.id} className="rounded-lg border border-border bg-surface-1 p-3 text-sm">
          <p className="text-xs text-muted mb-2">by {w.author}</p>
          <Markdown text={w.content} />
        </article>
      ))}
      {data.can_write && (
        <form onSubmit={save} className="space-y-2">
          <textarea value={draft} onChange={(e) => setDraft(e.target.value)} rows={5} maxLength={20_000}
            aria-label="Your writeup" placeholder="How did you solve it? Markdown works."
            className="w-full rounded-lg bg-surface-2 border border-border px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary/50" />
          <div className="flex items-center justify-between gap-3">
            <span className="text-xs text-muted">
              {data.mine ? (data.mine.is_approved ? "Published. Editing sends it back for review." : "Waiting for review.") : `At least ${MIN_LENGTH} characters.`}
            </span>
            <Button type="submit" variant="outline" disabled={busy || draft.trim().length < MIN_LENGTH}>Submit writeup</Button>
          </div>
        </form>
      )}
    </section>
  );
}
