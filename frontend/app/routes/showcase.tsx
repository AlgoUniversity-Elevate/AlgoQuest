// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router";
import { useTheme } from "~/lib/theme";
import { motion, AnimatePresence } from "framer-motion";
import {
  Github, ExternalLink, Search, Filter, X, Loader2,
  Plus, CheckCircle, Clock, XCircle, Layers, LogIn
} from "lucide-react";
import { Container, Button } from "~/components/ui";
import { useAuth } from "~/lib/auth";
import { api, type ShowcaseProject, type MyShowcaseSubmission } from "~/lib/api";
import { SubmitModal } from "~/components/showcase/SubmitModal";

// ── Card size slots (cycles every 9 cards) ────────────────────────────────────
// cols/rows in a 4-column grid with fixed row height

const SIZE_CYCLE = [
  { cols: 2, rows: 2 }, // 0: big square (feature)
  { cols: 1, rows: 1 }, // 1: small
  { cols: 1, rows: 2 }, // 2: tall
  { cols: 1, rows: 1 }, // 3: small
  { cols: 2, rows: 1 }, // 4: wide
  { cols: 1, rows: 1 }, // 5: small
  { cols: 1, rows: 1 }, // 6: small
  { cols: 1, rows: 2 }, // 7: tall
  { cols: 2, rows: 1 }, // 8: wide
];

function getSize(id: number) {
  return SIZE_CYCLE[id % SIZE_CYCLE.length];
}

// ── Creative textures ─────────────────────────────────────────────────────────

type TextureDef = {
  base: string; // CSS background
  overlay: (uid: string) => React.ReactNode;
};

const TEXTURES: TextureDef[] = [
  // 0 — Aurora: mesh gradient overlapping radials
  {
    base: "linear-gradient(135deg, #0f0c29, #302b63, #24243e)",
    overlay: (uid) => (
      <svg key={uid} className="absolute inset-0 w-full h-full" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <radialGradient id={`${uid}-a`} cx="30%" cy="40%"><stop offset="0%" stopColor="#a855f7" stopOpacity="0.6"/><stop offset="100%" stopColor="transparent"/></radialGradient>
          <radialGradient id={`${uid}-b`} cx="75%" cy="70%"><stop offset="0%" stopColor="#06b6d4" stopOpacity="0.5"/><stop offset="100%" stopColor="transparent"/></radialGradient>
        </defs>
        <rect width="100%" height="100%" fill={`url(#${uid}-a)`}/>
        <rect width="100%" height="100%" fill={`url(#${uid}-b)`}/>
      </svg>
    ),
  },
  // 1 — Halftone: dots shrinking outward from center
  {
    base: "linear-gradient(145deg, #1a0533, #4c0519)",
    overlay: (uid) => (
      <svg key={uid} className="absolute inset-0 w-full h-full opacity-40" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <pattern id={`${uid}-dots`} width="18" height="18" patternUnits="userSpaceOnUse">
            <circle cx="9" cy="9" r="3.5" fill="#f43f5e"/>
          </pattern>
          <radialGradient id={`${uid}-fade`} cx="50%" cy="50%" r="60%"><stop offset="0%" stopColor="white" stopOpacity="1"/><stop offset="100%" stopColor="white" stopOpacity="0"/></radialGradient>
          <mask id={`${uid}-mask`}><rect width="100%" height="100%" fill={`url(#${uid}-fade)`}/></mask>
        </defs>
        <rect width="100%" height="100%" fill={`url(#${uid}-dots)`} mask={`url(#${uid}-mask)`}/>
      </svg>
    ),
  },
  // 2 — Ocean: layered sine waves
  {
    base: "linear-gradient(180deg, #0c1445 0%, #0d4a6b 60%, #0891b2 100%)",
    overlay: (uid) => (
      <svg key={uid} className="absolute inset-0 w-full h-full" viewBox="0 0 400 300" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
        {[0,1,2,3].map(i => (
          <path key={i} d={`M0 ${180 + i*22} Q100 ${155 + i*22} 200 ${180 + i*22} Q300 ${205 + i*22} 400 ${180 + i*22} L400 300 L0 300 Z`}
            fill={`rgba(6,182,212,${0.06 + i * 0.05})`}/>
        ))}
      </svg>
    ),
  },
  // 3 — Topographic: contour lines
  {
    base: "linear-gradient(160deg, #064e3b, #065f46, #047857)",
    overlay: (uid) => (
      <svg key={uid} className="absolute inset-0 w-full h-full opacity-30" viewBox="0 0 400 300" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
        {[40,80,120,160,200].map((r,i) => (
          <ellipse key={i} cx="200" cy="150" rx={r} ry={r * 0.6} fill="none" stroke="#6ee7b7" strokeWidth="1.2"/>
        ))}
        {[20,55,95,140,185].map((r,i) => (
          <ellipse key={i+5} cx="300" cy="80" rx={r * 0.7} ry={r * 0.45} fill="none" stroke="#34d399" strokeWidth="0.8" opacity="0.6"/>
        ))}
      </svg>
    ),
  },
  // 4 — Ember: warm radial burst with sparks
  {
    base: "linear-gradient(145deg, #1c0a00, #7c2d12, #c2410c)",
    overlay: (uid) => (
      <svg key={uid} className="absolute inset-0 w-full h-full" viewBox="0 0 400 300" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <radialGradient id={`${uid}-burst`} cx="35%" cy="60%"><stop offset="0%" stopColor="#fbbf24" stopOpacity="0.7"/><stop offset="50%" stopColor="#ef4444" stopOpacity="0.3"/><stop offset="100%" stopColor="transparent"/></radialGradient>
        </defs>
        <rect width="100%" height="100%" fill={`url(#${uid}-burst)`}/>
        {[45,90,135,180,225,270,315,360].map((angle, i) => {
          const r = 0.6 * Math.PI * angle / 180;
          const x1 = 140, y1 = 180, len = 60 + (i % 3) * 30;
          return <line key={i} x1={x1} y1={y1} x2={x1 + Math.cos(r)*len} y2={y1 + Math.sin(r)*len} stroke="#fcd34d" strokeWidth="0.8" opacity="0.3"/>;
        })}
      </svg>
    ),
  },
  // 5 — Circuit: PCB trace lines
  {
    base: "linear-gradient(160deg, #030712, #0a1628, #0f2544)",
    overlay: (uid) => (
      <svg key={uid} className="absolute inset-0 w-full h-full opacity-50" viewBox="0 0 400 300" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
        {[
          "M20 60 H120 V40 H200 V80 H280 V60 H360",
          "M0 140 H80 V100 H180 V160 H260 V120 H400",
          "M60 220 H140 V200 H240 V240 H320 V200 H400",
          "M180 0 V50 H220 V30 H300 V80",
          "M100 300 V240 H60 V180",
        ].map((d, i) => <path key={i} d={d} fill="none" stroke="#22d3ee" strokeWidth="1.5"/>)}
        {[[120,40],[200,80],[280,60],[80,100],[180,160],[260,120],[140,200],[240,240]].map(([cx,cy], i) => (
          <circle key={i} cx={cx} cy={cy} r="4" fill="none" stroke="#22d3ee" strokeWidth="1.5"/>
        ))}
      </svg>
    ),
  },
  // 6 — Cosmic: star field + nebula blobs
  {
    base: "linear-gradient(135deg, #020617, #1e1b4b, #0f172a)",
    overlay: (uid) => (
      <svg key={uid} className="absolute inset-0 w-full h-full" viewBox="0 0 400 300" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <radialGradient id={`${uid}-neb`} cx="60%" cy="35%"><stop offset="0%" stopColor="#818cf8" stopOpacity="0.4"/><stop offset="100%" stopColor="transparent"/></radialGradient>
        </defs>
        <rect width="100%" height="100%" fill={`url(#${uid}-neb)`}/>
        {[[40,30],[90,80],[150,20],[200,110],[280,50],[320,140],[370,30],[60,180],[180,200],[340,220],[100,250],[260,270]].map(([x,y], i) => (
          <circle key={i} cx={x} cy={y} r={i%3===0?2:i%3===1?1:1.5} fill="white" opacity={0.4 + (i%4)*0.15}/>
        ))}
      </svg>
    ),
  },
  // 7 — Liquid: morphing blob shapes
  {
    base: "linear-gradient(160deg, #4a044e, #701a75, #86198f)",
    overlay: (uid) => (
      <svg key={uid} className="absolute inset-0 w-full h-full" viewBox="0 0 400 300" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <filter id={`${uid}-blur`}><feGaussianBlur stdDeviation="18"/></filter>
        </defs>
        <g filter={`url(#${uid}-blur)`} opacity="0.7">
          <circle cx="280" cy="80" r="90" fill="#e879f9"/>
          <circle cx="120" cy="200" r="70" fill="#c026d3"/>
          <circle cx="340" cy="230" r="50" fill="#a21caf"/>
        </g>
      </svg>
    ),
  },
  // 8 — Neon grid: glowing grid lines
  {
    base: "linear-gradient(160deg, #020617, #0c0a1e, #050514)",
    overlay: (uid) => (
      <svg key={uid} className="absolute inset-0 w-full h-full opacity-60" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <pattern id={`${uid}-g`} width="40" height="40" patternUnits="userSpaceOnUse">
            <path d="M 40 0 L 0 0 0 40" fill="none" stroke="#10b981" strokeWidth="0.6"/>
          </pattern>
          <radialGradient id={`${uid}-vignette`} cx="50%" cy="50%" r="70%"><stop offset="0%" stopColor="white" stopOpacity="1"/><stop offset="100%" stopColor="white" stopOpacity="0.1"/></radialGradient>
          <mask id={`${uid}-vm`}><rect width="100%" height="100%" fill={`url(#${uid}-vignette)`}/></mask>
        </defs>
        <rect width="100%" height="100%" fill={`url(#${uid}-g)`} mask={`url(#${uid}-vm)`}/>
        <line x1="50%" y1="0" x2="50%" y2="100%" stroke="#34d399" strokeWidth="1" opacity="0.4"/>
        <line x1="0" y1="50%" x2="100%" y2="50%" stroke="#34d399" strokeWidth="1" opacity="0.4"/>
      </svg>
    ),
  },
  // 9 — Watercolor: soft overlapping color washes
  {
    base: "linear-gradient(145deg, #fff7ed, #fef3c7, #fde68a)",
    overlay: (uid) => (
      <svg key={uid} className="absolute inset-0 w-full h-full" viewBox="0 0 400 300" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <filter id={`${uid}-wc`}><feGaussianBlur stdDeviation="22"/></filter>
        </defs>
        <g filter={`url(#${uid}-wc)`}>
          <circle cx="160" cy="120" r="110" fill="#fb923c" opacity="0.35"/>
          <circle cx="280" cy="160" r="90" fill="#f43f5e" opacity="0.25"/>
          <circle cx="80" cy="220" r="80" fill="#a78bfa" opacity="0.3"/>
        </g>
      </svg>
    ),
  },
];

function getTexture(id: number): TextureDef {
  return TEXTURES[id % TEXTURES.length];
}

// ── Project Card ──────────────────────────────────────────────────────────────

function ProjectCard({ project, cols, rows }: { project: ShowcaseProject; cols: number; rows: number }) {
  const texture = getTexture(project.id);
  const uid = `tx-${project.id}`;
  const initials = project.name.split(" ").map((p) => p[0]).join("").toUpperCase().slice(0, 2);
  const isLarge = cols >= 2 && rows >= 2;
  const isWide = cols >= 2 && rows === 1;
  const isTall = cols === 1 && rows >= 2;

  return (
    <Link to={`/showcase/${project.id}`} className="block h-full group">
      <motion.div
        initial={{ opacity: 0, scale: 0.96 }}
        animate={{ opacity: 1, scale: 1 }}
        whileHover={{ scale: 1.02 }}
        transition={{ duration: 0.25 }}
        className="relative w-full h-full rounded-2xl overflow-hidden border border-white/10 hover:border-white/25 transition-colors shadow-lg"
        style={{ background: texture.base }}
      >
        {/* Texture overlay */}
        {texture.overlay(uid)}

        {/* Hover dim */}
        <div className="absolute inset-0 bg-black/0 group-hover:bg-black/20 transition-colors duration-200 z-10" />

        {/* Content — always at bottom */}
        <div className="absolute inset-0 flex flex-col justify-end p-4 z-20">
          {/* GitHub + demo icons top-right on large cards */}
          {isLarge && (
            <div className="absolute top-4 right-4 flex gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
              <span className="w-7 h-7 rounded-full bg-black/40 backdrop-blur-sm flex items-center justify-center">
                <Github className="w-3.5 h-3.5 text-white" />
              </span>
              {project.demo_video_link && (
                <span className="w-7 h-7 rounded-full bg-black/40 backdrop-blur-sm flex items-center justify-center">
                  <ExternalLink className="w-3.5 h-3.5 text-white" />
                </span>
              )}
            </div>
          )}

          {/* Gradient fade at bottom */}
          <div className="absolute bottom-0 left-0 right-0 h-28 bg-gradient-to-t from-black/70 to-transparent rounded-b-2xl" />

          <div className="relative">
            {/* Tech tags */}
            <div className="flex flex-wrap gap-1.5 mb-2">
              {project.tech_stack.slice(0, isWide || isLarge ? 4 : 2).map((tech) => (
                <span key={tech} className="text-[10px] font-medium px-2 py-0.5 rounded-full bg-black/40 text-white/90 backdrop-blur-sm border border-white/20">
                  {tech}
                </span>
              ))}
            </div>

            {/* Title */}
            <h3 className={`font-bold text-white leading-tight mb-1.5 ${isLarge ? "text-xl" : isWide ? "text-base" : "text-sm"}`}>
              {project.project_title}
            </h3>

            {/* Author */}
            <div className="flex items-center gap-1.5">
              <div className="w-5 h-5 rounded-full bg-white/20 backdrop-blur-sm flex items-center justify-center text-[9px] font-bold text-white">
                {initials}
              </div>
              <span className="text-xs text-white/70">{project.name}</span>
            </div>
          </div>
        </div>
      </motion.div>
    </Link>
  );
}

// ── Main Page ─────────────────────────────────────────────────────────────────

export default function ShowcasePage() {
  const { isAuthenticated, isLoading: authLoading } = useAuth();
  const { colorMode } = useTheme();
  const isLight = colorMode === 'light';
  const navigate = useNavigate();
  const [projects, setProjects] = useState<ShowcaseProject[]>([]);
  const [mySubmission, setMySubmission] = useState<MyShowcaseSubmission | null>(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [filterCohort, setFilterCohort] = useState("");
  const [showModal, setShowModal] = useState(false);
  const [successMsg, setSuccessMsg] = useState("");
  const [showSignInHint, setShowSignInHint] = useState(false);
  const hintRef = useRef<HTMLDivElement>(null);

  // Load public wall immediately — no auth needed
  useEffect(() => {
    api.getShowcaseProjects()
      .then((wall) => setProjects(wall.projects))
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  // Load personal submission status once authenticated
  useEffect(() => {
    if (!isAuthenticated) return;
    api.getMyShowcaseSubmission()
      .then((r) => setMySubmission(r.submission))
      .catch(() => {});
  }, [isAuthenticated]);

  // Dismiss sign-in hint when clicking outside
  useEffect(() => {
    function handleClick(e: MouseEvent) {
      if (hintRef.current && !hintRef.current.contains(e.target as Node)) {
        setShowSignInHint(false);
      }
    }
    if (showSignInHint) document.addEventListener("mousedown", handleClick);
    return () => document.removeEventListener("mousedown", handleClick);
  }, [showSignInHint]);

  const cohorts = Array.from(new Set(projects.map((p) => p.cohort_name).filter(Boolean))) as string[];

  const filtered = projects.filter((p) => {
    const matchSearch = !search ||
      p.project_title.toLowerCase().includes(search.toLowerCase()) ||
      p.name.toLowerCase().includes(search.toLowerCase()) ||
      p.tech_stack.some((t) => t.toLowerCase().includes(search.toLowerCase()));
    const matchCohort = !filterCohort || p.cohort_name === filterCohort;
    return matchSearch && matchCohort;
  });

  function onSubmitSuccess() {
    setShowModal(false);
    setSuccessMsg("Project submitted! It'll appear on the wall after review.");
    api.getMyShowcaseSubmission().then((r) => setMySubmission(r.submission)).catch(() => {});
  }

  function handleSubmitClick() {
    if (!isAuthenticated) {
      setShowSignInHint(true);
    } else {
      setShowModal(true);
    }
  }

  function submissionChip() {
    if (!mySubmission) return null;
    const cfg = {
      pending: { icon: <Clock className="w-3 h-3" />, label: "Pending review", cls: isLight ? "text-yellow-700 bg-yellow-100 border-yellow-300" : "text-yellow-400 bg-yellow-900/20 border-yellow-800/40" },
      approved: { icon: <CheckCircle className="w-3 h-3" />, label: "On the wall!", cls: isLight ? "text-emerald-700 bg-emerald-100 border-emerald-300" : "text-emerald-400 bg-emerald-900/20 border-emerald-800/40" },
      rejected: { icon: <XCircle className="w-3 h-3" />, label: "Not approved", cls: isLight ? "text-red-700 bg-red-100 border-red-300" : "text-red-400 bg-red-900/20 border-red-800/40" },
    }[mySubmission.status];
    return (
      <span className={`hidden sm:inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-full border ${cfg.cls}`}>
        {cfg.icon} {cfg.label}
      </span>
    );
  }

  return (
    <div className="min-h-screen bg-background text-foreground">
      {/* Nav */}
      <div className="border-b border-border bg-background/80 sticky top-0 z-30 backdrop-blur-md">
        <Container>
          <div className="flex items-center justify-between py-4 gap-4">
            <div className="flex items-center gap-3">
              <Link
                to={isAuthenticated ? "/dashboard" : "/"}
                className="text-muted hover:text-foreground transition-colors text-sm"
              >
                ← {isAuthenticated ? "Dashboard" : "Home"}
              </Link>
              <span className="text-border">/</span>
              <div className="flex items-center gap-2">
                <Layers className="w-4 h-4 text-emerald-400" />
                <span className="font-semibold text-foreground">Project Showcase</span>
              </div>
            </div>
            <div className="flex items-center gap-3">
              {submissionChip()}
              <div className="relative" ref={hintRef}>
                <Button size="sm" onClick={handleSubmitClick}>
                  <Plus className="w-4 h-4 mr-1.5" /> Submit Project
                </Button>
                {showSignInHint && (
                  <div className="absolute right-0 top-full mt-2 w-56 bg-gray-900 border border-white/10 rounded-xl p-3 shadow-xl z-50">
                    <p className="text-xs text-gray-300 mb-2.5">Sign in to submit your project to the showcase.</p>
                    <Link
                      to="/signin?redirect=/showcase"
                      className="flex items-center justify-center gap-1.5 w-full bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold px-3 py-1.5 rounded-lg transition-colors"
                    >
                      <LogIn className="w-3.5 h-3.5" /> Sign in
                    </Link>
                  </div>
                )}
              </div>
            </div>
          </div>
        </Container>
      </div>

      <Container className="py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-foreground mb-2">Student Projects</h1>
          <p className="text-muted">Explore what fellow students have built.</p>
        </div>

        {/* Success banner */}
        <AnimatePresence>
          {successMsg && (
            <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }}
              className="mb-6 flex items-center gap-3 bg-emerald-900/20 border border-emerald-800/40 rounded-xl px-4 py-3">
              <CheckCircle className="w-4 h-4 text-emerald-400 shrink-0" />
              <p className="text-sm text-emerald-300">{successMsg}</p>
              <button onClick={() => setSuccessMsg("")} className="ml-auto text-emerald-600 hover:text-emerald-400"><X className="w-4 h-4" /></button>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Search + filter */}
        <div className="flex gap-3 mb-8 flex-wrap">
          <div className="relative flex-1 min-w-48">
            <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500" />
            <input
              className="w-full bg-surface-2 border border-border rounded-xl pl-10 pr-4 py-2.5 text-sm text-foreground placeholder:text-muted focus:outline-none focus:border-emerald-500 transition-colors"
              placeholder="Search projects, names, technologies..."
              value={search} onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          {cohorts.length > 0 && (
            <div className="relative">
              <Filter className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500" />
              <select
                className="bg-surface-2 border border-border rounded-xl pl-10 pr-8 py-2.5 text-sm text-foreground focus:outline-none focus:border-emerald-500 appearance-none cursor-pointer"
                value={filterCohort} onChange={(e) => setFilterCohort(e.target.value)}
              >
                <option value="">All cohorts</option>
                {cohorts.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
          )}
        </div>

        {/* Mosaic grid */}
        {loading ? (
          <div className="flex items-center justify-center py-32">
            <Loader2 className="w-6 h-6 text-emerald-400 animate-spin" />
          </div>
        ) : filtered.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-32 text-center">
            <Layers className="w-12 h-12 text-muted mb-4" />
            <p className="text-muted text-lg font-medium mb-2">
              {projects.length === 0 ? "No projects yet" : "No projects match your search"}
            </p>
            <p className="text-muted text-sm mb-6">
              {projects.length === 0 ? "Be the first to submit your project to the showcase!" : "Try a different search term."}
            </p>
            {projects.length === 0 ? (
              <Button onClick={() => setShowModal(true)}><Plus className="w-4 h-4 mr-1.5" /> Submit Your Project</Button>
            ) : (
              <Button
                onClick={() => {
                  setSearch("");
                  setFilterCohort("");
                }}
              >
                Clear filters
              </Button>
             )}
          </div>
        ) : (
          <div
            className="grid gap-3"
            style={{
              gridTemplateColumns: "repeat(4, 1fr)",
              gridAutoRows: "180px",
              gridAutoFlow: "dense",
            }}
          >
            {filtered.map((project) => {
              const size = getSize(project.id);
              return (
                <div
                  key={project.id}
                  style={{
                    gridColumn: `span ${size.cols}`,
                    gridRow: `span ${size.rows}`,
                  }}
                >
                  <ProjectCard project={project} cols={size.cols} rows={size.rows} />
                </div>
              );
            })}
          </div>
        )}
      </Container>

      <AnimatePresence>
        {showModal && <SubmitModal onClose={() => setShowModal(false)} onSuccess={onSubmitSuccess} />}
      </AnimatePresence>
    </div>
  );
}
