// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router";
import { CheckCircle2, Copy, Flag, Loader2, LogOut, Search, Users, Clock, Lock, Droplet } from "lucide-react";
import { Container, Button } from "~/components/ui";
import { CtfHeader } from "~/components/ctf/CtfHeader";
import { Countdown } from "~/components/ctf/Countdown";
import { TierSidebar } from "~/components/ctf/TierSidebar";
import { ChallengeModal } from "~/components/ctf/ChallengeModal";
import { Scoreboard } from "~/components/ctf/Scoreboard";
import { Markdown } from "~/components/ctf/Markdown";
import {
  api, ApiError, type CtfChallengeSummary, type CtfEventDetail, type CtfPhase, type CtfScoreboard, type CtfTeam,
} from "~/lib/api";
import { useAuth } from "~/lib/auth";
import { useToast } from "~/lib/toast";
import { CATEGORY_META, DIFFICULTY_META, PHASE_META, formatDateTime } from "~/lib/ctf";

export function meta() {
  return [{ title: "CTF | AlgoUniversity" }];
}

type Tab = "challenges" | "scoreboard" | "about" | "team";

function RegistrationPanel({ detail, slug, onDone }: { detail: CtfEventDetail; slug: string; onDone: (t: CtfTeam) => void }) {
  const toast = useToast();
  const ev = detail.event;
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);

  async function go(body: Parameters<typeof api.registerCtf>[1]) {
    setBusy(true);
    try {
      const r = await api.registerCtf(slug, body);
      toast.success("You're in!");
      onDone(r.my_team);
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : "Registration failed");
    } finally {
      setBusy(false);
    }
  }

  if (!ev.registration_open) return <p className="text-muted text-center py-10">Registration is closed for this event.</p>;
  const inputCls = "w-full rounded-lg bg-surface-2 border border-border px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary/50";
  return (
    <div className="max-w-2xl mx-auto rounded-2xl border border-border bg-card p-6 space-y-6">
      <div>
        <h2 className="text-xl font-semibold">Join {ev.title}</h2>
        <p className="text-sm text-muted mt-1">{ev.team_mode === "team" ? `Play solo or in a team of up to ${ev.max_team_size}.` : "This event is solo only."}</p>
      </div>
      <Button onClick={() => go({ action: "solo" })} disabled={busy} className="w-full">Play solo</Button>
      {ev.team_mode === "team" && (
        <div className="grid sm:grid-cols-2 gap-4">
          <form onSubmit={(e) => { e.preventDefault(); go({ action: "create", name: name.trim() }); }} className="space-y-2">
            <label className="text-sm font-medium" htmlFor="team-name">Create a team</label>
            <input id="team-name" className={inputCls} placeholder="Team name" value={name} onChange={(e) => setName(e.target.value)} minLength={3} maxLength={60} required />
            <Button type="submit" variant="outline" disabled={busy || name.trim().length < 3} className="w-full">Create team</Button>
          </form>
          <form onSubmit={(e) => { e.preventDefault(); go({ action: "join", invite_code: code.trim() }); }} className="space-y-2">
            <label className="text-sm font-medium" htmlFor="invite">Join with invite code</label>
            <input id="invite" className={`${inputCls} font-mono`} placeholder="Invite code" value={code} onChange={(e) => setCode(e.target.value)} required />
            <Button type="submit" variant="outline" disabled={busy || !code.trim()} className="w-full">Join team</Button>
          </form>
        </div>
      )}
    </div>
  );
}

function TeamPanel({ team, slug, canLeave, onLeft }: { team: CtfTeam; slug: string; canLeave: boolean; onLeft: () => void }) {
  const toast = useToast();
  return (
    <div className="max-w-xl rounded-2xl border border-border bg-card p-6 space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-semibold">{team.name}</h2>
        {team.is_solo && <span className="text-xs text-muted">Solo</span>}
      </div>
      <ul className="divide-y divide-border text-sm">
        {team.members.map((m, i) => <li key={i} className="py-2 flex justify-between"><span>{m.name}</span>{m.is_captain && <span className="text-xs text-accent">Captain</span>}</li>)}
      </ul>
      {team.invite_code && (
        <div>
          <p className="text-xs text-muted mb-1">Invite code — share with teammates</p>
          <div className="flex gap-2">
            <code className="flex-1 rounded-lg bg-surface-3 border border-border px-3 py-2 font-mono text-sm">{team.invite_code}</code>
            <Button variant="outline" onClick={() => navigator.clipboard?.writeText(team.invite_code!).then(() => toast.success("Copied"))} aria-label="Copy invite code"><Copy className="w-4 h-4" /></Button>
          </div>
        </div>
      )}
      {canLeave && (
        <Button variant="outline" onClick={async () => { try { await api.leaveCtf(slug); onLeft(); } catch (e) { toast.error(e instanceof ApiError ? e.message : "Could not leave"); } }}>
          <LogOut className="w-4 h-4 mr-2" /> Leave team
        </Button>
      )}
    </div>
  );
}

export default function CtfEventPage() {
  const { slug = "" } = useParams();
  const { isAuthenticated, isLoading: authLoading } = useAuth();
  const [detail, setDetail] = useState<CtfEventDetail | null>(null);
  const [missing, setMissing] = useState(false);
  const [tab, setTab] = useState<Tab>("challenges");
  const [challenges, setChallenges] = useState<CtfChallengeSummary[] | null>(null);
  const [gate, setGate] = useState<string | null>(null); // error code blocking challenge access
  const [team, setTeam] = useState<CtfTeam | null>(null);
  const [board, setBoard] = useState<CtfScoreboard | null>(null);
  const [openId, setOpenId] = useState<number | null>(null);
  const [query, setQuery] = useState("");
  const [cat, setCat] = useState<string>("all");
  const [hideSolved, setHideSolved] = useState(false);

  const loadDetail = useCallback(() => {
    api.getCtfEvent(slug).then((d) => { setDetail(d); setTeam(d.my_team); }).catch((e) => { if (e instanceof ApiError && e.status === 404) setMissing(true); });
  }, [slug]);

  const loadChallenges = useCallback(() => {
    if (!isAuthenticated) { setChallenges(null); return; }
    api.getCtfChallenges(slug)
      .then((r) => { setChallenges(r.challenges); setGate(null); if (r.my_team) setTeam(r.my_team); })
      .catch((e) => { setChallenges(null); setGate(e instanceof ApiError ? ((e.data as { code?: string }).code ?? "error") : "error"); });
  }, [slug, isAuthenticated]);

  const loadBoard = useCallback(() => { api.getCtfScoreboard(slug).then(setBoard).catch(() => {}); }, [slug]);

  useEffect(() => { if (!authLoading) loadDetail(); }, [authLoading, isAuthenticated, loadDetail]);
useEffect(() => {
  if (detail?.event.title) {
    document.title = `${detail.event.title} | CTF | AlgoUniversity`;
  }
}, [detail?.event.title]);
  useEffect(() => { if (!authLoading) loadChallenges(); }, [authLoading, loadChallenges, team?.id]);
  useEffect(() => {
    if (tab !== "scoreboard") return;
    loadBoard();
    const t = setInterval(loadBoard, 5_000) // unchanged boards cost a 304;
    return () => clearInterval(t);
  }, [tab, loadBoard]);

  const phase: CtfPhase = detail?.event.phase ?? "live";
  const filtered = useMemo(() => (challenges ?? []).filter((c) =>
    (cat === "all" || c.category === cat) && (!hideSolved || !c.solved) && c.title.toLowerCase().includes(query.toLowerCase())), [challenges, cat, hideSolved, query]);
  const categories = useMemo(() => Array.from(new Set((challenges ?? []).map((c) => c.category))), [challenges]);
  const solvedCount = (challenges ?? []).filter((c) => c.solved).length;

  if (missing) {
    return (<div className="min-h-screen bg-background text-foreground"><CtfHeader backTo="/ctf" backLabel="All events" /><Container className="py-24 text-center"><h1 className="text-2xl font-semibold">Event not found</h1><Link to="/ctf" className="text-primary hover:underline mt-4 inline-block">Back to CTF Arena</Link></Container></div>);
  }
  if (!detail) {
    return (<div className="min-h-screen bg-background"><CtfHeader backTo="/ctf" backLabel="All events" /><div className="flex justify-center py-24"><Loader2 className="w-6 h-6 animate-spin text-muted" /></div></div>);
  }

  const ev = detail.event;
  const pm = PHASE_META[phase];
  const tabs: { id: Tab; label: string }[] = [
    { id: "challenges", label: "Challenges" }, { id: "scoreboard", label: "Scoreboard" }, { id: "about", label: "About & rules" },
    ...(team ? [{ id: "team" as Tab, label: "My team" }] : []),
  ];

  return (
    <div className="min-h-screen bg-background text-foreground">
      <CtfHeader backTo="/ctf" backLabel="All events" />
      <Container className="py-8 space-y-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className={`text-xs px-2 py-0.5 rounded-full border ${pm.color}`}>{pm.label}</span>
              {phase === "live" && ev.ends_at && <span className="text-xs text-muted inline-flex items-center gap-1"><Clock className="w-3.5 h-3.5" /> ends in <Countdown target={ev.ends_at} /></span>}
              {phase === "upcoming" && <span className="text-xs text-muted inline-flex items-center gap-1"><Clock className="w-3.5 h-3.5" /> starts in <Countdown target={ev.starts_at} /></span>}
            </div>
            <h1 className="text-2xl md:text-3xl font-bold">{ev.title}</h1>
            {ev.tagline && <p className="text-muted mt-1">{ev.tagline}</p>}
          </div>
          {team && <div className="text-sm text-right"><p className="text-muted">Playing as</p><p className="font-semibold">{team.name}</p>{challenges && <p className="text-xs text-muted">{solvedCount}/{challenges.length} solved</p>}</div>}
        </div>

        <div role="tablist" className="flex gap-1 border-b border-border overflow-x-auto">
          {tabs.map((t) => (
            <button key={t.id} role="tab" aria-selected={tab === t.id} onClick={() => setTab(t.id)}
              className={`px-4 py-2.5 text-sm whitespace-nowrap border-b-2 -mb-px transition-colors ${tab === t.id ? "border-primary text-foreground" : "border-transparent text-muted hover:text-foreground"}`}>{t.label}</button>
          ))}
        </div>

        {tab === "challenges" && (
          <div>
            {!isAuthenticated && !authLoading ? (
              <div className="text-center py-16 space-y-4"><Lock className="w-8 h-8 mx-auto text-muted" /><p className="text-muted">Sign in to view challenges and submit flags.</p><Link to="/signin" className="inline-flex rounded-lg bg-primary text-primary-foreground px-5 py-2.5 text-sm font-medium">Sign in</Link></div>
            ) : gate === "not_registered" ? (
              <RegistrationPanel detail={detail} slug={slug} onDone={(t) => { setTeam(t); loadDetail(); }} />
            ) : gate === "not_started" ? (
              <div className="text-center py-16"><Clock className="w-8 h-8 mx-auto text-muted mb-3" /><p className="text-lg font-medium">Challenges unlock when the event starts</p><p className="text-muted mt-1">Starts {formatDateTime(ev.starts_at)} · in <Countdown target={ev.starts_at} /></p>
                {!team && <div className="mt-8"><RegistrationPanel detail={detail} slug={slug} onDone={(t) => { setTeam(t); loadDetail(); }} /></div>}</div>
            ) : gate === "enrollment_required" ? (
              <p className="text-center py-16 text-muted">This event is open to enrolled students only. <Link to="/dashboard" className="text-primary hover:underline">Go to your courses</Link></p>
            ) : gate ? (
              <p className="text-center py-16 text-error">Couldn't load challenges. Please try again.</p>
            ) : !challenges ? (
              <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 animate-spin text-muted" /></div>
            ) : (
              <div className={ev.kind === "practice" ? "grid gap-6 lg:grid-cols-[16rem_minmax(0,1fr)]" : ""}>
              {ev.kind === "practice" && <TierSidebar challenges={challenges} onSelect={setOpenId} />}
              <div className="space-y-5">
                <div className="flex flex-wrap items-center gap-3">
                  <div className="relative flex-1 min-w-[200px] max-w-sm">
                    <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
                    <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search challenges" aria-label="Search challenges"
                      className="w-full rounded-lg bg-surface-2 border border-border pl-9 pr-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary/50" />
                  </div>
                  <label className="inline-flex items-center gap-2 text-sm text-muted"><input type="checkbox" checked={hideSolved} onChange={(e) => setHideSolved(e.target.checked)} /> Hide solved</label>
                </div>
                <div className="flex flex-wrap gap-2">
                  {["all", ...categories].map((c) => (
                    <button key={c} onClick={() => setCat(c)} aria-pressed={cat === c}
                      className={`text-xs px-3 py-1 rounded-full border transition-colors ${cat === c ? "bg-primary text-primary-foreground border-primary" : "border-border text-muted hover:text-foreground"}`}>
                      {c === "all" ? "All" : CATEGORY_META[c as keyof typeof CATEGORY_META]?.label ?? c}
                    </button>
                  ))}
                </div>
                {filtered.length === 0 ? (
                  <p className="text-center text-muted py-12">{challenges.length === 0 ? "No challenges have been released yet." : "No challenges match your filters."}</p>
                ) : (
                  <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                    {filtered.map((c) => {
                      const cm = CATEGORY_META[c.category];
                      return (
                        <button key={c.id} onClick={() => setOpenId(c.id)}
                          className={`text-left rounded-xl border p-4 transition-colors hover:border-primary/60 focus:outline-none focus-visible:ring-2 focus-visible:ring-primary ${c.solved ? "border-green-500/40 bg-green-500/5" : "border-border bg-card"}`}>
                          <div className="flex items-center justify-between mb-2">
                            <span className={`text-[11px] px-2 py-0.5 rounded-full border ${cm.color}`}>{cm.label}</span>
                            {c.solved ? <CheckCircle2 className="w-4 h-4 text-green-400" aria-label="Solved" /> : <span className={`text-xs ${DIFFICULTY_META[c.difficulty].color}`}>{DIFFICULTY_META[c.difficulty].label}</span>}
                          </div>
                          <h3 className="font-semibold leading-snug">{c.title}</h3>
                          <div className="mt-3 flex items-center justify-between text-xs text-muted">
                            <span className="font-semibold text-foreground tabular-nums">{c.points} pts</span>
                            <span className="inline-flex items-center gap-1"><Flag className="w-3 h-3" />{c.solves} solve{c.solves === 1 ? "" : "s"}</span>
                          </div>
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
              </div>
            )}
          </div>
        )}

        {tab === "scoreboard" && <Scoreboard board={board} />}

        {tab === "about" && (
          <div className="grid gap-8 lg:grid-cols-3">
            <div className="lg:col-span-2 space-y-8">
              {ev.description && <section><h2 className="text-lg font-semibold mb-3">About</h2><Markdown text={ev.description} /></section>}
              {ev.rules && <section><h2 className="text-lg font-semibold mb-3">Rules</h2><Markdown text={ev.rules} /></section>}
              {ev.prizes && <section><h2 className="text-lg font-semibold mb-3">Prizes</h2><Markdown text={ev.prizes} /></section>}
            </div>
            <aside className="rounded-xl border border-border bg-card p-5 text-sm space-y-3 h-fit">
              <div className="flex justify-between"><span className="text-muted">Format</span><span>{ev.team_mode === "team" ? `Teams ≤ ${ev.max_team_size}` : "Solo"}</span></div>
              {ev.starts_at && <div className="flex justify-between"><span className="text-muted">Starts</span><span>{formatDateTime(ev.starts_at)}</span></div>}
              {ev.ends_at && <div className="flex justify-between"><span className="text-muted">Ends</span><span>{formatDateTime(ev.ends_at)}</span></div>}
              {ev.freeze_at && <div className="flex justify-between"><span className="text-muted">Scoreboard freeze</span><span>{formatDateTime(ev.freeze_at)}</span></div>}
              <div className="flex justify-between"><span className="text-muted">Challenges</span><span>{ev.challenge_count}</span></div>
              <div className="flex justify-between"><span className="text-muted inline-flex items-center gap-1"><Users className="w-3.5 h-3.5" />Players</span><span>{ev.participant_count}</span></div>
              <div className="flex justify-between items-center"><span className="text-muted inline-flex items-center gap-1"><Droplet className="w-3.5 h-3.5" />Scoring</span><span>Dynamic</span></div>
            </aside>
          </div>
        )}

        {tab === "team" && team && (
          <TeamPanel team={team} slug={slug} canLeave={!detail.event.kind.includes("practice") && phase === "upcoming"} onLeft={() => { setTeam(null); setTab("challenges"); loadDetail(); loadChallenges(); }} />
        )}
      </Container>

      <ChallengeModal
        slug={slug} challengeId={openId} phase={phase} onClose={() => setOpenId(null)}
        onSolved={() => { loadChallenges(); if (tab === "scoreboard") loadBoard(); }}
      />
    </div>
  );
}
