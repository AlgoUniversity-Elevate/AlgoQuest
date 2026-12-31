// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { motion } from "framer-motion";
import {
  Github, ExternalLink, ArrowLeft, Calendar, User,
  Loader2, MessageSquare, Send, Layers
} from "lucide-react";
import { Container, Button, Badge } from "~/components/ui";
import { Navbar } from "~/components/layout";
import { useAuth } from "~/lib/auth";
import { api, type ShowcaseProject, type ShowcaseFeedback } from "~/lib/api";
import { AnalyticsEvent, track } from "~/lib/analytics";

// ── Textures (shared with wall) ───────────────────────────────────────────────

type TextureDef = { base: string; overlay: (uid: string) => React.ReactNode };

const TEXTURES: TextureDef[] = [
  { base: "linear-gradient(135deg, #0f0c29, #302b63, #24243e)", overlay: (uid) => (<svg key={uid} className="absolute inset-0 w-full h-full" xmlns="http://www.w3.org/2000/svg"><defs><radialGradient id={`${uid}-a`} cx="30%" cy="40%"><stop offset="0%" stopColor="#a855f7" stopOpacity="0.6"/><stop offset="100%" stopColor="transparent"/></radialGradient><radialGradient id={`${uid}-b`} cx="75%" cy="70%"><stop offset="0%" stopColor="#06b6d4" stopOpacity="0.5"/><stop offset="100%" stopColor="transparent"/></radialGradient></defs><rect width="100%" height="100%" fill={`url(#${uid}-a)`}/><rect width="100%" height="100%" fill={`url(#${uid}-b)`}/></svg>) },
  { base: "linear-gradient(145deg, #1a0533, #4c0519)", overlay: (uid) => (<svg key={uid} className="absolute inset-0 w-full h-full opacity-40" xmlns="http://www.w3.org/2000/svg"><defs><pattern id={`${uid}-dots`} width="18" height="18" patternUnits="userSpaceOnUse"><circle cx="9" cy="9" r="3.5" fill="#f43f5e"/></pattern><radialGradient id={`${uid}-fade`} cx="50%" cy="50%" r="60%"><stop offset="0%" stopColor="white" stopOpacity="1"/><stop offset="100%" stopColor="white" stopOpacity="0"/></radialGradient><mask id={`${uid}-mask`}><rect width="100%" height="100%" fill={`url(#${uid}-fade)`}/></mask></defs><rect width="100%" height="100%" fill={`url(#${uid}-dots)`} mask={`url(#${uid}-mask)`}/></svg>) },
  { base: "linear-gradient(180deg, #0c1445 0%, #0d4a6b 60%, #0891b2 100%)", overlay: (uid) => (<svg key={uid} className="absolute inset-0 w-full h-full" viewBox="0 0 400 300" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">{[0,1,2,3].map(i => (<path key={i} d={`M0 ${180+i*22} Q100 ${155+i*22} 200 ${180+i*22} Q300 ${205+i*22} 400 ${180+i*22} L400 300 L0 300 Z`} fill={`rgba(6,182,212,${0.06+i*0.05})`}/>))}</svg>) },
  { base: "linear-gradient(160deg, #064e3b, #065f46, #047857)", overlay: (uid) => (<svg key={uid} className="absolute inset-0 w-full h-full opacity-30" viewBox="0 0 400 300" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">{[40,80,120,160,200].map((r,i)=>(<ellipse key={i} cx="200" cy="150" rx={r} ry={r*0.6} fill="none" stroke="#6ee7b7" strokeWidth="1.2"/>))}{[20,55,95,140,185].map((r,i)=>(<ellipse key={i+5} cx="300" cy="80" rx={r*0.7} ry={r*0.45} fill="none" stroke="#34d399" strokeWidth="0.8" opacity="0.6"/>))}</svg>) },
  { base: "linear-gradient(145deg, #1c0a00, #7c2d12, #c2410c)", overlay: (uid) => (<svg key={uid} className="absolute inset-0 w-full h-full" viewBox="0 0 400 300" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg"><defs><radialGradient id={`${uid}-burst`} cx="35%" cy="60%"><stop offset="0%" stopColor="#fbbf24" stopOpacity="0.7"/><stop offset="50%" stopColor="#ef4444" stopOpacity="0.3"/><stop offset="100%" stopColor="transparent"/></radialGradient></defs><rect width="100%" height="100%" fill={`url(#${uid}-burst)`}/></svg>) },
  { base: "linear-gradient(160deg, #030712, #0a1628, #0f2544)", overlay: (uid) => (<svg key={uid} className="absolute inset-0 w-full h-full opacity-50" viewBox="0 0 400 300" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">{["M20 60 H120 V40 H200 V80 H280 V60 H360","M0 140 H80 V100 H180 V160 H260 V120 H400","M60 220 H140 V200 H240 V240 H320 V200 H400"].map((d,i)=>(<path key={i} d={d} fill="none" stroke="#22d3ee" strokeWidth="1.5"/>))}{[[120,40],[200,80],[280,60],[80,100],[180,160],[260,120]].map(([cx,cy],i)=>(<circle key={i} cx={cx} cy={cy} r="4" fill="none" stroke="#22d3ee" strokeWidth="1.5"/>))}</svg>) },
  { base: "linear-gradient(135deg, #020617, #1e1b4b, #0f172a)", overlay: (uid) => (<svg key={uid} className="absolute inset-0 w-full h-full" viewBox="0 0 400 300" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg"><defs><radialGradient id={`${uid}-neb`} cx="60%" cy="35%"><stop offset="0%" stopColor="#818cf8" stopOpacity="0.4"/><stop offset="100%" stopColor="transparent"/></radialGradient></defs><rect width="100%" height="100%" fill={`url(#${uid}-neb)`}/>{[[40,30],[90,80],[150,20],[200,110],[280,50],[320,140],[370,30],[60,180],[180,200],[340,220]].map(([x,y],i)=>(<circle key={i} cx={x} cy={y} r={i%3===0?2:1.5} fill="white" opacity={0.4+(i%4)*0.15}/>))}</svg>) },
  { base: "linear-gradient(160deg, #4a044e, #701a75, #86198f)", overlay: (uid) => (<svg key={uid} className="absolute inset-0 w-full h-full" viewBox="0 0 400 300" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg"><defs><filter id={`${uid}-blur`}><feGaussianBlur stdDeviation="18"/></filter></defs><g filter={`url(#${uid}-blur)`} opacity="0.7"><circle cx="280" cy="80" r="90" fill="#e879f9"/><circle cx="120" cy="200" r="70" fill="#c026d3"/><circle cx="340" cy="230" r="50" fill="#a21caf"/></g></svg>) },
  { base: "linear-gradient(160deg, #020617, #0c0a1e, #050514)", overlay: (uid) => (<svg key={uid} className="absolute inset-0 w-full h-full opacity-60" xmlns="http://www.w3.org/2000/svg"><defs><pattern id={`${uid}-g`} width="40" height="40" patternUnits="userSpaceOnUse"><path d="M 40 0 L 0 0 0 40" fill="none" stroke="#10b981" strokeWidth="0.6"/></pattern><radialGradient id={`${uid}-vignette`} cx="50%" cy="50%" r="70%"><stop offset="0%" stopColor="white" stopOpacity="1"/><stop offset="100%" stopColor="white" stopOpacity="0.1"/></radialGradient><mask id={`${uid}-vm`}><rect width="100%" height="100%" fill={`url(#${uid}-vignette)`}/></mask></defs><rect width="100%" height="100%" fill={`url(#${uid}-g)`} mask={`url(#${uid}-vm)`}/></svg>) },
  { base: "linear-gradient(145deg, #fff7ed, #fef3c7, #fde68a)", overlay: (uid) => (<svg key={uid} className="absolute inset-0 w-full h-full" viewBox="0 0 400 300" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg"><defs><filter id={`${uid}-wc`}><feGaussianBlur stdDeviation="22"/></filter></defs><g filter={`url(#${uid}-wc)`}><circle cx="160" cy="120" r="110" fill="#fb923c" opacity="0.35"/><circle cx="280" cy="160" r="90" fill="#f43f5e" opacity="0.25"/><circle cx="80" cy="220" r="80" fill="#a78bfa" opacity="0.3"/></g></svg>) },
];

function getTexture(id: number): TextureDef {
  return TEXTURES[id % TEXTURES.length];
}

// ── Avatar ────────────────────────────────────────────────────────────────────

function Avatar({ initials, base, size = "md" }: { initials: string; base: string; size?: "sm" | "md" }) {
  const sz = size === "sm" ? "w-8 h-8 text-xs" : "w-11 h-11 text-sm";
  return (
    <div className={`${sz} rounded-full flex items-center justify-center font-bold text-white shrink-0`} style={{ background: base }}>
      {initials}
    </div>
  );
}

// ── Sidebar Project Mini-Card ─────────────────────────────────────────────────

function MiniCard({ project }: { project: ShowcaseProject }) {
  const texture = getTexture(project.id);
  const uid = `mini-${project.id}`;
  return (
    <Link to={`/showcase/${project.id}`} className="block group">
      <div className="rounded-xl overflow-hidden border border-white/10 hover:border-white/20 transition-colors bg-gray-900">
        <div className="relative h-20 overflow-hidden" style={{ background: texture.base }}>
          {texture.overlay(uid)}
        </div>
        <div className="p-3">
          <p className="text-xs font-medium text-white group-hover:text-emerald-400 transition-colors line-clamp-1">
            {project.project_title}
          </p>
          <div className="flex flex-wrap gap-1 mt-1.5">
            {project.tech_stack.slice(0, 2).map((t) => (
              <span key={t} className="text-[9px] px-1.5 py-0.5 rounded-full bg-gray-800 text-gray-400">{t}</span>
            ))}
          </div>
        </div>
      </div>
    </Link>
  );
}

// ── Main Page ─────────────────────────────────────────────────────────────────

export default function ShowcaseDetailPage() {
  const { user, isAuthenticated, isLoading: authLoading } = useAuth();
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  const [project, setProject] = useState<ShowcaseProject | null>(null);
  const [related, setRelated] = useState<ShowcaseProject[]>([]);
  const [loading, setLoading] = useState(true);
  const [feedbackText, setFeedbackText] = useState("");
  const [submittingFeedback, setSubmittingFeedback] = useState(false);

  const isStaff = (user as { is_staff?: boolean } | null)?.is_staff;

  useEffect(() => {
    if (!id) return;

    Promise.all([
      api.getShowcaseProject(Number(id)),
      api.getShowcaseProjects(),
    ]).then(([detail, all]) => {
      setProject(detail.project);
      track(AnalyticsEvent.SHOWCASE_PROJECT_VIEWED, { project_id: Number(id), cohort_slug: detail.project.cohort_slug });
      const others = all.projects.filter((p) => p.id !== Number(id));
      const sameCohort = others.filter((p) => p.cohort_slug && p.cohort_slug === detail.project.cohort_slug);
      const picks = sameCohort.length >= 3 ? sameCohort : others;
      setRelated(picks.slice(0, 4));
    }).catch(() => navigate("/showcase")).finally(() => setLoading(false));
  }, [id]);

  async function submitFeedback(e: React.FormEvent) {
    e.preventDefault();
    if (!project || !feedbackText.trim()) return;
    setSubmittingFeedback(true);
    try {
      const { feedback } = await api.addShowcaseFeedback(project.id, feedbackText.trim());
      setProject((p) => p ? { ...p, feedback: [...p.feedback, feedback] } : p);
      setFeedbackText("");
    } catch (err) {
      console.error(err);
    } finally {
      setSubmittingFeedback(false);
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-950 flex flex-col">
        <Navbar contextLabel="Project Showcase" />
        <div className="flex-1 flex items-center justify-center">
          <Loader2 className="w-6 h-6 text-emerald-400 animate-spin" />
        </div>
      </div>
    );
  }

  if (!project) return null;

  const texture = getTexture(project.id);
  const initials = project.name.split(" ").map((p) => p[0]).join("").toUpperCase().slice(0, 2);

  function relativeTime(iso: string) {
    const diff = Date.now() - new Date(iso).getTime();
    const days = Math.floor(diff / 86400000);
    if (days === 0) return "today";
    if (days === 1) return "yesterday";
    if (days < 7) return `${days} days ago`;
    if (days < 30) return `${Math.floor(days / 7)} weeks ago`;
    return `${Math.floor(days / 30)} months ago`;
  }

  return (
    <div className="min-h-screen bg-gray-950 text-white">
      <Navbar contextLabel="Project Showcase" />

      <Container className="py-8">
        <div className="flex items-center gap-2 mb-6 text-sm text-gray-400">
          <Link to="/showcase" className="flex items-center gap-1.5 hover:text-white transition-colors shrink-0">
            <ArrowLeft className="w-4 h-4" /> Project Showcase
          </Link>
          <span>/</span>
          <span className="text-white truncate max-w-64">{project.project_title}</span>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-[1fr_280px] gap-8">
          {/* Main content */}
          <div>
            {/* Texture preview */}
            <motion.div
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              className="relative h-52 md:h-64 rounded-2xl overflow-hidden mb-6"
              style={{ background: texture.base }}
            >
              {texture.overlay(`detail-${project.id}`)}
              {/* Tags overlay */}
              <div className="absolute bottom-4 left-4 flex flex-wrap gap-2">
                {project.tech_stack.map((t) => (
                  <span key={t} className="text-xs font-medium px-3 py-1 rounded-full bg-black/40 text-white backdrop-blur-sm border border-white/20">
                    {t}
                  </span>
                ))}
              </div>
            </motion.div>

            {/* Title row */}
            <div className="flex flex-col sm:flex-row sm:items-start gap-4 mb-6">
              <div className="flex-1">
                <div className="flex flex-wrap gap-2 mb-2">
                  {project.cohort_name && (
                    <Badge variant="default">{project.cohort_name}</Badge>
                  )}
                </div>
                <h1 className="text-2xl md:text-3xl font-bold text-white">{project.project_title}</h1>
              </div>
              <div className="flex gap-2 shrink-0">
                <a href={project.project_github_url} target="_blank" rel="noopener noreferrer">
                  <Button variant="outline" size="sm">
                    <Github className="w-4 h-4 mr-1.5" /> View on GitHub
                  </Button>
                </a>
                {project.demo_video_link && (
                  <a href={project.demo_video_link} target="_blank" rel="noopener noreferrer">
                    <Button size="sm">
                      <ExternalLink className="w-4 h-4 mr-1.5" /> Live Demo
                    </Button>
                  </a>
                )}
              </div>
            </div>

            {/* Author + date */}
            <div className="flex flex-wrap gap-3 mb-8">
              <div className="flex items-center gap-2 bg-gray-900 border border-white/10 rounded-full px-3 py-1.5">
                <Avatar initials={initials} base={texture.base} size="sm" />
                <span className="text-sm text-gray-300">{project.name}</span>
              </div>
              <div className="flex items-center gap-2 bg-gray-900 border border-white/10 rounded-full px-3 py-1.5">
                <Github className="w-3.5 h-3.5 text-gray-500" />
                <a
                  href={`https://github.com/${project.github_id}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-sm text-gray-300 hover:text-white transition-colors"
                >
                  @{project.github_id}
                </a>
              </div>
              <div className="flex items-center gap-2 bg-gray-900 border border-white/10 rounded-full px-3 py-1.5">
                <Calendar className="w-3.5 h-3.5 text-gray-500" />
                <span className="text-sm text-gray-300">{new Date(project.submitted_at).toLocaleDateString("en-US", { month: "long", year: "numeric" })}</span>
              </div>
            </div>

            <hr className="border-white/10 mb-8" />

            {/* About */}
            {project.short_description && (
              <section className="mb-8">
                <h2 className="text-xl font-semibold text-white mb-3">About this project</h2>
                <p className="text-gray-300 leading-relaxed">{project.short_description}</p>
              </section>
            )}

            {/* Tech Stack */}
            <section className="mb-8">
              <h2 className="text-xl font-semibold text-white mb-4">Tech Stack</h2>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                {project.tech_stack.map((tech, i) => (
                  <div key={tech} className="flex items-center gap-2.5 bg-gray-900 border border-white/10 rounded-xl px-4 py-3">
                    <span className={`w-2 h-2 rounded-full shrink-0 ${
                      i % 4 === 0 ? "bg-blue-400" :
                      i % 4 === 1 ? "bg-emerald-400" :
                      i % 4 === 2 ? "bg-gray-400" : "bg-orange-400"
                    }`} />
                    <span className="text-sm text-gray-200">{tech}</span>
                  </div>
                ))}
              </div>
            </section>

            {/* Mentor Feedback */}
            <section>
              <h2 className="text-xl font-semibold text-white mb-4 flex items-center gap-2">
                <MessageSquare className="w-5 h-5 text-gray-500" />
                Mentor Feedback
                {project.feedback.length > 0 && (
                  <span className="text-sm font-normal bg-gray-800 text-gray-400 rounded-full px-2 py-0.5">{project.feedback.length}</span>
                )}
              </h2>

              {project.feedback.length === 0 && !isStaff && (
                <p className="text-gray-500 text-sm">No mentor feedback yet.</p>
              )}

              <div className="space-y-3 mb-6">
                {project.feedback.map((fb) => (
                  <FeedbackCard key={fb.id} fb={fb} relativeTime={relativeTime} />
                ))}
              </div>

              {/* Mentor input */}
              {isStaff && (
                <form onSubmit={submitFeedback} className="flex gap-3 items-start">
                  <div className="w-9 h-9 rounded-full bg-gray-800 flex items-center justify-center shrink-0">
                    <User className="w-4 h-4 text-gray-500" />
                  </div>
                  <div className="flex-1 relative">
                    <textarea
                      className="w-full bg-gray-900 border border-gray-700 rounded-xl px-4 py-3 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-emerald-500 transition-colors resize-none"
                      rows={3}
                      placeholder="Leave feedback for this project..."
                      value={feedbackText}
                      onChange={(e) => setFeedbackText(e.target.value)}
                    />
                    <div className="flex justify-end mt-2">
                      <Button type="submit" size="sm" disabled={!feedbackText.trim() || submittingFeedback}>
                        {submittingFeedback ? <Loader2 className="w-4 h-4 animate-spin mr-1.5" /> : <Send className="w-4 h-4 mr-1.5" />}
                        Post
                      </Button>
                    </div>
                  </div>
                </form>
              )}
            </section>
          </div>

          {/* Sidebar */}
          <aside className="space-y-6">
            {related.length > 0 && (
              <div>
                <h3 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-3 flex items-center gap-2">
                  <Layers className="w-4 h-4" />
                  {project.cohort_name ? `More from this batch` : "More projects"}
                </h3>
                <div className="space-y-3">
                  {related.map((p) => <MiniCard key={p.id} project={p} />)}
                </div>
                <Link
                  to="/showcase"
                  className="mt-4 block text-center text-xs text-emerald-400 hover:text-emerald-300 transition-colors"
                >
                  View all projects →
                </Link>
              </div>
            )}
          </aside>
        </div>
      </Container>
    </div>
  );
}

function FeedbackCard({ fb, relativeTime }: { fb: ShowcaseFeedback; relativeTime: (s: string) => string }) {
  return (
    <div className="bg-gray-900 border border-white/10 rounded-xl p-4">
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-full bg-emerald-900 flex items-center justify-center text-xs font-bold text-emerald-300">
            {fb.author_initials}
          </div>
          <div>
            <span className="text-sm font-medium text-white">{fb.author_name}</span>
            {fb.is_mentor && (
              <span className="ml-2 text-[10px] font-semibold px-1.5 py-0.5 rounded bg-emerald-900/50 text-emerald-400 border border-emerald-800/50">
                MENTOR
              </span>
            )}
          </div>
        </div>
        <span className="text-xs text-gray-500">{relativeTime(fb.created_at)}</span>
      </div>
      <p className="text-sm text-gray-300 leading-relaxed">{fb.content}</p>
    </div>
  );
}
