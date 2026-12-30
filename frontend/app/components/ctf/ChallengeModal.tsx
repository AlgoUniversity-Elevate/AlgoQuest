// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useEffect, useState } from "react";
import { CheckCircle2, Download, Lightbulb, Loader2, Lock, Send, Droplet, Terminal, TerminalSquare, Copy, Check } from "lucide-react";
import { Modal, Button } from "~/components/ui";
import { api, ApiError, type CtfChallengeDetail, type CtfPhase } from "~/lib/api";
import { useToast } from "~/lib/toast";
import { CATEGORY_META, DIFFICULTY_META } from "~/lib/ctf";
import { Markdown } from "./Markdown";
import { InstancePanel } from "./InstancePanel";
import { Writeups } from "./Writeups";
import { TerminalPanel } from "./TerminalPanel";

interface Props {
  slug: string;
  challengeId: number | null;
  phase: CtfPhase;
  onClose: () => void;
  onSolved: () => void;
}

export function ChallengeModal({ slug, challengeId, phase, onClose, onSolved }: Props) {
  const toast = useToast();
  const [ch, setCh] = useState<CtfChallengeDetail | null>(null);
  const [flag, setFlag] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<{ ok: boolean; text: string } | null>(null);
  const [showTerminal, setShowTerminal] = useState(false);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    setCh(null); setFlag(""); setResult(null); setShowTerminal(false);
    if (challengeId == null) return;
    let cancelled = false;
    api.getCtfChallenge(slug, challengeId)
      .then((r) => { if (!cancelled) setCh(r.challenge); })
      .catch((e) => { toast.error(e instanceof ApiError ? e.message : "Could not load challenge"); onClose(); });
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [slug, challengeId]);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!ch || !flag.trim() || busy) return;
    setBusy(true);
    try {
      const r = await api.submitCtfFlag(slug, ch.id, flag.trim());
      setResult({ ok: r.status !== "incorrect", text: r.status === "correct" ? `${r.message} +${r.points} pts${r.first_blood ? " · First blood!" : ""}` : r.message });
      if (r.status === "correct") {
        setCh({ ...ch, solved: true, solves: ch.solves + 1 });
        onSolved();
      } else if (r.status === "incorrect") {
        setCh({ ...ch, attempts: ch.attempts + 1 });
      }
      if (r.status !== "incorrect") setFlag("");
    } catch (err) {
      setResult({ ok: false, text: err instanceof ApiError ? err.message : "Submission failed" });
    } finally {
      setBusy(false);
    }
  }

  async function unlock(hintId: number, cost: number) {
    if (!ch) return;
    if (cost > 0 && !window.confirm(`Unlocking this hint costs your team ${cost} points. Continue?`)) return;
    try {
      const { hint } = await api.unlockCtfHint(slug, ch.id, hintId);
      setCh({ ...ch, hints: ch.hints.map((h) => (h.id === hint.id ? hint : h)) });
      onSolved();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Could not unlock hint");
    }
  }

  const cat = ch ? CATEGORY_META[ch.category] : null;
  const attemptsLeft = ch && ch.max_attempts ? Math.max(ch.max_attempts - ch.attempts, 0) : null;

  const plainPasswordTier = ch && (ch.tier === "script-kiddie" || ch.tier === "hacker");
  const sshLogin = ch?.connection_info?.startsWith("ssh ") ? ch.connection_info : null;

  function copyConnection() {
    if (!sshLogin) return;
    navigator.clipboard.writeText(sshLogin).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    }).catch(() => {});
  }

  const body = ch && (
        <div className="space-y-5">
          <div className="flex flex-wrap items-center gap-2 text-xs">
            {cat && <span className={`px-2 py-0.5 rounded-full border ${cat.color}`}>{cat.label}</span>}
            <span className={DIFFICULTY_META[ch.difficulty].color}>{DIFFICULTY_META[ch.difficulty].label}</span>
            <span className="text-muted">· {ch.points} pts · {ch.solves} solve{ch.solves === 1 ? "" : "s"}</span>
            {ch.author && <span className="text-muted">· by {ch.author}</span>}
            {ch.solved && <span className="ml-auto inline-flex items-center gap-1 text-green-400"><CheckCircle2 className="w-4 h-4" /> Solved</span>}
          </div>

          <Markdown text={ch.description} />

          {ch.connection_info && (
            <div className="flex items-center gap-2 rounded-lg bg-surface-3 border border-border px-3 py-2 font-mono text-xs break-all">
              <Terminal className="w-4 h-4 shrink-0 text-muted" /> <span className="flex-1">{ch.connection_info}</span>
              {sshLogin && (
                <button type="button" onClick={copyConnection} title="Copy" aria-label="Copy SSH command"
                  className="shrink-0 p-1 rounded text-muted hover:text-foreground hover:bg-surface-2 transition-colors">
                  {copied ? <Check className="w-3.5 h-3.5 text-green-400" /> : <Copy className="w-3.5 h-3.5" />}
                </button>
              )}
            </div>
          )}

          {sshLogin && (
            <button type="button" onClick={() => setShowTerminal((v) => !v)}
              className="inline-flex items-center gap-2 text-xs px-3 py-1.5 rounded-lg border border-border hover:bg-surface-2 transition-colors">
              <TerminalSquare className="w-3.5 h-3.5" /> {showTerminal ? "Hide terminal" : "Open terminal here"}
            </button>
          )}

          {ch.has_instance && <InstancePanel slug={slug} challengeId={ch.id} live={phase === "live"} />}

          {ch.files.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {ch.files.map((f) => (
                <button key={f.id} type="button" onClick={() => api.downloadCtfFile(slug, ch.id, f).catch(() => toast.error("Download failed"))}
                  className="inline-flex items-center gap-2 text-xs px-3 py-1.5 rounded-lg border border-border hover:bg-surface-2 transition-colors">
                  <Download className="w-3.5 h-3.5" /> {f.name}
                </button>
              ))}
            </div>
          )}

          {ch.hints.length > 0 && (
            <div className="space-y-2">
              {ch.hints.map((h, i) => (
                <div key={h.id} className="rounded-lg border border-border bg-surface-1 px-3 py-2 text-sm">
                  {h.unlocked ? (
                    <div className="flex gap-2"><Lightbulb className="w-4 h-4 mt-0.5 text-accent shrink-0" /><span>{h.content}</span></div>
                  ) : (
                    <button type="button" onClick={() => unlock(h.id, h.cost)} disabled={phase !== "live"}
                      className="w-full flex items-center justify-between text-muted hover:text-foreground disabled:opacity-50">
                      <span className="inline-flex items-center gap-2"><Lock className="w-4 h-4" /> Hint {i + 1}</span>
                      <span className="text-xs">{h.cost > 0 ? `−${h.cost} pts` : "Free"}</span>
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}

          {ch.recent_solvers.length > 0 && (
            <p className="text-xs text-muted">
              Solved by {ch.recent_solvers.slice(0, 3).map((s, i) => (
                <span key={i}>{i > 0 && ", "}{s.first_blood && <Droplet className="inline w-3 h-3 text-red-400 mr-0.5" aria-label="First blood" />}{s.team}</span>
              ))}{ch.solves > 3 ? ` and ${ch.solves - 3} more` : ""}
            </p>
          )}

          <form onSubmit={submit} className="space-y-2">
            <div className="flex gap-2">
              <input
                value={flag} onChange={(e) => setFlag(e.target.value)} placeholder={plainPasswordTier ? "the password you found" : "AQ{...}"} autoComplete="off" spellCheck={false}
                disabled={ch.solved || phase !== "live" || attemptsLeft === 0} aria-label="Flag"
                className="flex-1 min-w-0 rounded-lg bg-surface-2 border border-border px-3 py-2 font-mono text-sm focus:outline-none focus:ring-2 focus:ring-primary/50 disabled:opacity-50"
              />
              <Button type="submit" disabled={!flag.trim() || busy || ch.solved || phase !== "live" || attemptsLeft === 0}>
                {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}<span className="ml-2">Submit</span>
              </Button>
            </div>
            <div className="flex justify-between text-xs">
              <span role="status" className={result ? (result.ok ? "text-green-400" : "text-red-400") : "text-muted"}>
                {result?.text ?? (phase !== "live" ? "This event is not accepting submissions." : "")}
              </span>
              {attemptsLeft !== null && <span className="text-muted">{attemptsLeft} attempt{attemptsLeft === 1 ? "" : "s"} left</span>}
            </div>
          </form>

          {(ch.solved || phase === "ended") && <Writeups key={ch.id} slug={slug} challengeId={ch.id} />}
        </div>
  );

  return (
    <Modal isOpen={challengeId !== null} onClose={onClose} size={showTerminal ? "xl" : "lg"} title={ch?.title ?? "Loading…"}>
      {!ch ? (
        <div className="py-12 flex justify-center"><Loader2 className="w-6 h-6 animate-spin text-muted" /></div>
      ) : showTerminal ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 lg:h-[70vh]">
          <div className="overflow-y-auto pr-1 lg:h-full">{body}</div>
          <div className="lg:h-full">
            <TerminalPanel />
          </div>
        </div>
      ) : (
        body
      )}
    </Modal>
  );
}
