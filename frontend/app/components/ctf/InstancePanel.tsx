// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useEffect, useState } from "react";
import { Loader2, Server, Square } from "lucide-react";
import { Button } from "~/components/ui";
import { api, ApiError, type CtfInstance } from "~/lib/api";
import { useToast } from "~/lib/toast";

/** Start, watch and stop this team's container for a challenge. */
export function InstancePanel({ slug, challengeId, live }: { slug: string; challengeId: number; live: boolean }) {
  const toast = useToast();
  const [instance, setInstance] = useState<CtfInstance | null>(null);
  const [busy, setBusy] = useState(false);
  const status = instance?.status;

  useEffect(() => {
    let cancelled = false;
    const load = () => api.getCtfInstance(slug, challengeId)
      .then((r) => { if (!cancelled) setInstance(r.instance); })
      .catch(() => {});
    load();
    // Poll quickly while it boots, slowly once it is up.
    const timer = setInterval(load, status === "pending" || status === "stopping" ? 2000 : 15_000);
    return () => { cancelled = true; clearInterval(timer); };
  }, [slug, challengeId, status]);

  async function change(action: "start" | "stop") {
    setBusy(true);
    try {
      const r = await (action === "start" ? api.startCtfInstance : api.stopCtfInstance)(slug, challengeId);
      setInstance(r.instance);
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : "Could not change the instance");
    } finally {
      setBusy(false);
    }
  }

  const running = status === "running";
  const active = running || status === "pending";
  return (
    <div className="rounded-lg border border-border bg-surface-1 px-3 py-2 flex flex-wrap items-center gap-3 text-sm">
      <Server className="w-4 h-4 shrink-0 text-muted" />
      <div className="flex-1 min-w-0" role="status">
        {running ? (
          <>
            {instance!.connection.startsWith("http") ? (
              <a href={instance!.connection} target="_blank" rel="noopener noreferrer" className="font-mono text-xs text-primary break-all hover:underline">{instance!.connection}</a>
            ) : (
              <code className="font-mono text-xs break-all">{instance!.connection}</code>
            )}
            <p className="text-xs text-muted">Stops at {new Date(instance!.expires_at).toLocaleTimeString()}</p>
          </>
        ) : status === "pending" ? (
          <span className="inline-flex items-center gap-2 text-muted"><Loader2 className="w-3.5 h-3.5 animate-spin" /> Starting your instance…</span>
        ) : (
          <span className="text-muted">{status === "failed" ? "The instance failed to start." : "This challenge runs on your own instance."}</span>
        )}
      </div>
      {active ? (
        <Button type="button" variant="outline" disabled={busy} onClick={() => change("stop")}><Square className="w-3.5 h-3.5 mr-2" />Stop</Button>
      ) : (
        <Button type="button" disabled={busy || !live} onClick={() => change("start")}>Start instance</Button>
      )}
    </div>
  );
}
