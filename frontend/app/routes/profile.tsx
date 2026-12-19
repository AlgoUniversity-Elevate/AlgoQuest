// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import {
  useEffect,
  useRef,
  useCallback,
  useState,
  type FormEvent,
  type ReactNode,
} from "react";
import { Link, useNavigate } from "react-router";
import { motion, AnimatePresence } from "framer-motion";
import {
  BookOpen,
  Flame,
  Calendar,
  Target,
  MapPin,
  Globe,
  LinkedinIcon,
  GithubIcon,
  Edit2,
  Lock,
  Check,
  ChevronDown,
  Loader2,
  Camera,
  Mail,
  Layers,
  Trophy,
  CheckCircle2,
  Plus,
  ExternalLink,
  Code2,
  LayoutDashboard,
  User,
  LogOut,
} from "lucide-react";
import { Button, Card, CardContent, Badge, Input } from "~/components/ui";
import { useAuth } from "~/lib/auth";
import { useToast } from "~/lib/toast";
import { api, type ProfileData, type ProfileEnrollment } from "~/lib/api";
import { SubmitModal } from "~/components/showcase/SubmitModal";
import { StickyHeader } from "~/components/vsl";
import { AnalyticsEvent, track } from "~/lib/analytics";

// ── Badge helpers ────────────────────────────────────────────────────────
// Convert badge name to the slug used in /badges/*.svg filenames.
// "First Step" → "first-step" | "Half Way There" → "half-way-there"
function badgeNameToSlug(name: string): string {
  return name
    .toLowerCase()
    .replace(/\s+/g, "-")
    .replace(/[^a-z0-9-]/g, "");
}

// All maps keyed by name slug (always consistent, unlike badge.id from API)
const BADGE_SVG: Record<string, string> = {
  first_step: "/public/badges/first-step.png",
  week_warrior: "/public/badges/week-warrior.png",
  month_champion: "/public/badges/month-champion.png",
  quiz_master: "/public/badges/quiz-master.png",
  half_way: "/public/badges/half-way-there.png",
  course_complete: "/public/badges/course-complete.png",
  early_bird: "/public/badges/early-bird.png",
  dedicated_learner: "/public/badges/dedicated-learner.png",
};

const BADGE_GLOW: Record<string, string> = {
  first_step: "rgba(6,182,212,0.45)",
  week_warrior: "rgba(217,119,6,0.45)",
  month_champion: "rgba(168,85,247,0.45)",
  quiz_master: "rgba(6,182,212,0.45)",
  half_way: "rgba(234,179,8,0.45)",
  course_complete: "rgba(16,185,129,0.45)",
  early_bird: "rgba(245,158,11,0.45)",
  dedicated_learner: "rgba(59,130,246,0.45)",
};

const BADGE_RING: Record<string, string> = {
  first_step: "#06b6d4",
  week_warrior: "#d97706",
  month_champion: "#a855f7",
  quiz_master: "#22d3ee",
  half_way: "#eab308",
  course_complete: "#10b981",
  early_bird: "#f59e0b",
  dedicated_learner: "#3b82f6",
};
// ── Helpers ───────────────────────────────────────────────────────────────────
function getInitials(name: string) {
  return name
    .split(" ")
    .map((n) => n[0])
    .join("")
    .substring(0, 2)
    .toUpperCase();
}

function relativeTime(iso: string): string {
  const diff = Date.now() - new Date(iso).getTime();
  const days = Math.floor(diff / 86400000);
  if (days === 0) return "today";
  if (days === 1) return "yesterday";
  if (days < 7) return `${days} days ago`;
  if (days < 30) return `${Math.floor(days / 7)} weeks ago`;
  if (days < 365) return `${Math.floor(days / 30)} months ago`;
  return `${Math.floor(days / 365)} years ago`;
}

// ── Confetti Canvas ───────────────────────────────────────────────────────────
function ConfettiCanvas({ run }: { run: boolean }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    if (!run) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
    const COLORS = [
      "#10b981",
      "#34d399",
      "#6ee7b7",
      "#f59e0b",
      "#fbbf24",
      "#fcd34d",
      "#8b5cf6",
      "#a78bfa",
      "#c4b5fd",
      "#06b6d4",
      "#22d3ee",
      "#67e8f9",
      "#f43f5e",
      "#fb7185",
      "#fda4af",
    ];
    type Particle = {
      x: number;
      y: number;
      vx: number;
      vy: number;
      color: string;
      alpha: number;
      size: number;
      rot: number;
      rotSpeed: number;
      shape: "rect" | "circle" | "ribbon";
    };
    const particles: Particle[] = Array.from({ length: 180 }, () => ({
      x: Math.random() * canvas.width,
      y: -20 - Math.random() * 200,
      vx: (Math.random() - 0.5) * 4,
      vy: 2 + Math.random() * 5,
      color: COLORS[Math.floor(Math.random() * COLORS.length)],
      alpha: 1,
      size: 6 + Math.random() * 8,
      rot: Math.random() * Math.PI * 2,
      rotSpeed: (Math.random() - 0.5) * 0.15,
      shape: (["rect", "circle", "ribbon"] as const)[
        Math.floor(Math.random() * 3)
      ],
    }));
    let animId: number;
    const startTime = performance.now();
    function draw(now: number) {
      if (!ctx || !canvas) return;
      const elapsed = now - startTime;
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      let allDone = true;
      for (const p of particles) {
        p.x += p.vx;
        p.y += p.vy;
        p.vy += 0.12;
        p.rot += p.rotSpeed;
        p.vx *= 0.995;
        if (elapsed > 2200) p.alpha = Math.max(0, p.alpha - 0.018);
        if (p.alpha > 0 && p.y < canvas.height + 40) allDone = false;
        ctx.save();
        ctx.globalAlpha = p.alpha;
        ctx.translate(p.x, p.y);
        ctx.rotate(p.rot);
        ctx.fillStyle = p.color;
        if (p.shape === "rect")
          ctx.fillRect(-p.size / 2, -p.size / 4, p.size, p.size / 2);
        else if (p.shape === "circle") {
          ctx.beginPath();
          ctx.arc(0, 0, p.size / 2.5, 0, Math.PI * 2);
          ctx.fill();
        } else ctx.fillRect(-p.size / 2, -p.size / 6, p.size, p.size / 5);
        ctx.restore();
      }
      if (!allDone && elapsed < 5000) animId = requestAnimationFrame(draw);
      else {
        canvas.style.pointerEvents = "none";
        ctx.clearRect(0, 0, canvas.width, canvas.height);
      }
    }
    animId = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(animId);
  }, [run]);
  if (!run) return null;
  return (
    <canvas
      ref={canvasRef}
      className="fixed inset-0 z-50 pointer-events-none"
      style={{ width: "100vw", height: "100vh" }}
    />
  );
}

// ── Badge SVG icon ────────────────────────────────────────────────────────────
// Path is derived purely from badge.name — completely independent of badge.id.
// "First Step"      → /badges/first-step.svg
// "Half Way There"  → /badges/half-way-there.svg
function BadgeSvgIcon({ id, name }: { id: string; name: string }) {
  const [failed, setFailed] = useState(false);

  const src = BADGE_SVG[id];

  if (!src || failed) {
    return <span className="text-4xl select-none">🏅</span>;
  }

  return (
    <img
      src={src}
      alt={name}
      className="w-20 h-20 object-contain drop-shadow-lg"
      onError={() => setFailed(true)}
    />
  );
}

// ── Badge Card ────────────────────────────────────────────────────────────────
function BadgeCard({
  badge,
}: {
  badge: {
    id: string;
    name: string;
    description: string;
    icon: string;
    unlocked: boolean;
    unlockedAt: string | null;
  };
}) {
  const isNew = badge.unlockedAt
    ? Date.now() - new Date(badge.unlockedAt).getTime() < 7 * 86400000
    : false;
  // Use name slug for consistent glow/ring lookup (badge.id is unreliable)
  const ringColor = BADGE_RING[badge.id] ?? "#10b981";
  const glowColor = BADGE_GLOW[badge.id] ?? "rgba(16,185,129,0.4)";
  return (
    <motion.div
      whileHover={badge.unlocked ? { scale: 1.04, y: -3 } : {}}
      transition={{ type: "spring", stiffness: 300, damping: 20 }}
      className="relative group"
    >
      <div
        className={`relative rounded-2xl border transition-all duration-300 overflow-hidden ${
          badge.unlocked
            ? "bg-surface-2 border-white/10 shadow-xl"
            : "bg-surface-1 border-border/30 opacity-50 grayscale"
        }`}
        style={
          badge.unlocked
            ? {
                boxShadow: `0 0 32px 0 ${glowColor}, 0 2px 16px 0 rgba(0,0,0,0.5)`,
              }
            : {}
        }
      >
        {badge.unlocked && (
          <div className="absolute inset-0 pointer-events-none overflow-hidden rounded-2xl">
            <div className="absolute -inset-full bg-gradient-to-r from-transparent via-white/6 to-transparent -skew-x-12 animate-[shimmer_3.5s_ease-in-out_infinite]" />
          </div>
        )}
        {!badge.unlocked && (
          <div className="absolute top-2 right-2 z-10">
            <Lock className="w-3.5 h-3.5 text-muted" />
          </div>
        )}
        <div className="p-4 flex flex-col items-center text-center gap-2.5">
          <div
            className="relative flex items-center justify-center w-20 h-20 rounded-full"
            style={
              badge.unlocked
                ? {
                    background: `radial-gradient(circle at 60% 35%, ${glowColor} 0%, transparent 70%)`,
                    boxShadow: `0 0 0 2px ${ringColor}55, 0 0 18px 2px ${glowColor}`,
                  }
                : { background: "transparent" }
            }
          >
            <BadgeSvgIcon id={badge.id} name={badge.name} />
          </div>
          <div>
            <p className="font-bold text-sm text-foreground leading-snug">
              {badge.name}
            </p>
            <p className="text-[10px] text-muted mt-0.5 leading-snug">
              {badge.description}
            </p>
            {badge.unlocked && (
              <p
                className="text-[10px] font-semibold mt-1.5"
                style={{ color: ringColor }}
              >
                ✓{" "}
                {badge.unlockedAt
                  ? `Unlocked ${relativeTime(badge.unlockedAt)}`
                  : "Unlocked"}
              </p>
            )}
            {!badge.unlocked && (
              <p className="text-[10px] text-muted mt-1.5">🔒 Locked</p>
            )}
          </div>
        </div>
      </div>
    </motion.div>
  );
}

// ── Skeleton ──────────────────────────────────────────────────────────────────
function Skeleton({ className = "" }: { className?: string }) {
  return (
    <div className={`animate-pulse bg-surface-2 rounded-xl ${className}`} />
  );
}

// ── Circular Progress ─────────────────────────────────────────────────────────
function CircularProgress({
  percent,
  size = 100,
}: {
  percent: number;
  size?: number;
}) {
  const strokeWidth = 7;
  const r = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * r;
  const offset = circumference - (Math.min(percent, 100) / 100) * circumference;
  return (
    <svg width={size} height={size} className="-rotate-90">
      <circle
        cx={size / 2}
        cy={size / 2}
        r={r}
        fill="none"
        stroke="#1f2937"
        strokeWidth={strokeWidth}
      />
      <circle
        cx={size / 2}
        cy={size / 2}
        r={r}
        fill="none"
        stroke="#10b981"
        strokeWidth={strokeWidth}
        strokeDasharray={circumference}
        strokeDashoffset={offset}
        strokeLinecap="round"
        style={{ transition: "stroke-dashoffset 1s ease-out" }}
      />
    </svg>
  );
}

// ── Stat Mini-Card ────────────────────────────────────────────────────────────
function MiniStat({
  icon,
  label,
  value,
  iconBg,
}: {
  icon: ReactNode;
  label: string;
  value: string;
  iconBg: string;
}) {
  return (
    <div className="rounded-xl border border-border bg-surface-1 p-4 flex flex-col gap-2">
      <div
        className={`w-8 h-8 rounded-lg ${iconBg} flex items-center justify-center`}
      >
        {icon}
      </div>
      <p className="text-xl font-bold text-foreground leading-none">{value}</p>
      <p className="text-[11px] text-muted uppercase tracking-wide font-semibold">
        {label}
      </p>
    </div>
  );
}

// ── Activity Heatmap ──────────────────────────────────────────────────────────

function cellColor(count: number) {
  if (count === 0) return "bg-surface-3";
  if (count <= 2) return "bg-red-950";
  if (count <= 4) return "bg-red-900";
  if (count <= 6) return "bg-red-800";
  if (count <= 8) return "bg-red-700";
  if (count <= 10) return "bg-red-600";
  if (count <= 15) return "bg-red-500";
  return "bg-red-400";
}

function ActivityHeatmap({
  data,
  range,
}: {
  data: { date: string; count: number }[];
  range: "3m" | "6m" | "1y";
}) {
  const countMap: Record<string, number> = {};
  data.forEach((d) => {
    countMap[d.date] = d.count;
  });
  const [tooltip, setTooltip] = useState<{
    x: number;
    y: number;
    text: string;
  } | null>(null);
  const tooltipRef = useRef<HTMLDivElement>(null);
  const today = new Date();
  const start = new Date(today);
  const rangeDays = { "3m": 90, "6m": 180, "1y": 365 };
  const days = rangeDays[range];
  start.setDate(start.getDate() - days - start.getDay());
  const weeks: { date: Date; count: number; future: boolean }[][] = [];
  const cursor = new Date(start);
  const weekCount = Math.ceil((days + 6) / 7);
  while (weeks.length < weekCount) {
    const week: { date: Date; count: number; future: boolean }[] = [];
    for (let d = 0; d < 7; d++) {
      const ds = cursor.toISOString().split("T")[0];
      week.push({
        date: new Date(cursor),
        count: countMap[ds] || 0,
        future: cursor > today,
      });
      cursor.setDate(cursor.getDate() + 1);
    }
    weeks.push(week);
  }
  const monthLabels: { label: string; col: number }[] = [];
  let lastMonth = -1;
  weeks.forEach((week, wi) => {
    const m = week[0].date.getMonth();
    if (m !== lastMonth) {
      monthLabels.push({
        label: week[0].date.toLocaleString("default", { month: "short" }),
        col: wi,
      });
      lastMonth = m;
    }
  });
  const totalActivity = data.reduce((sum, d) => sum + d.count, 0);

  return (
    <>
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-base font-semibold text-foreground">
          Learning Activity
        </h3>
        <span className="text-xs text-muted">
          {totalActivity} contributions in the last{" "}
          {range === "3m" ? "3 months" : range === "6m" ? "6 months" : "year"}
        </span>
      </div>
      <div className="w-full">
        <div className="flex gap-0.5 mb-1 pl-10">
          {weeks.map((_, wi) => {
            const ml = monthLabels.find((m) => m.col === wi);
            return (
              <div
                key={wi}
                className="flex-1 overflow-visible whitespace-nowrap text-[10px] text-muted"
              >
                {ml?.label ?? ""}
              </div>
            );
          })}
        </div>
        <div className="flex gap-0.5">
          <div className="flex flex-col gap-1 w-10 pt-[2px] shrink-0">
            {["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].map((d, i) => (
              <div
                key={d}
                className={`h-3 text-[9px] leading-none text-muted flex items-center justify-end pr-2 ${i % 2 !== 0 ? "" : "opacity-0"}`}
              >
                {d}
              </div>
            ))}
          </div>
          <div className="flex gap-0.5 flex-1">
            {weeks.map((week, wi) => (
              <div key={wi} className="flex flex-col gap-1 flex-1">
                {week.map((day, di) => {
                  const fmt = day.date.toLocaleDateString("en-US", {
                    weekday: "short",
                    month: "short",
                    day: "numeric",
                  });
                  const dateStr = day.date.toISOString().split("T")[0];
                  return (
                    <div
                      key={di}
                      onMouseEnter={(e) => {
                        const rect = (
                          e.currentTarget as HTMLElement
                        ).getBoundingClientRect();
                        const tip =
                          day.count > 0
                            ? `${fmt} — ${day.count} activit${day.count !== 1 ? "ies" : "y"}`
                            : fmt;
                        setTooltip({
                          x: rect.left + rect.width / 2,
                          y: rect.bottom + 8,
                          text: tip,
                        });
                      }}
                      onMouseLeave={() => setTooltip(null)}
                      className={`h-3 rounded-[3px] transition-all cursor-pointer flex-1 min-w-0 ${day.future ? "opacity-0" : cellColor(day.count)} hover:ring-1 hover:ring-primary hover:scale-125`}
                    />
                  );
                })}
              </div>
            ))}
          </div>
        </div>
        <div className="flex items-center gap-1.5 mt-3 justify-end">
          <span className="text-[10px] text-muted mr-0.5">Less</span>
          {[0, 1, 2, 3, 5].map((c) => (
            <div key={c} className={`w-3 h-3 rounded-sm ${cellColor(c)}`} />
          ))}
          <span className="text-[10px] text-muted ml-0.5">More</span>
        </div>
      </div>
      {tooltip && (
        <div
          ref={tooltipRef}
          className="fixed bg-surface-2 border border-border rounded-lg px-3 py-2 text-xs z-50 shadow-2xl pointer-events-none whitespace-nowrap"
          style={{
            left: `${tooltip.x}px`,
            top: `${tooltip.y}px`,
            transform: "translateX(-50%)",
          }}
        >
          <p className="font-semibold text-foreground">{tooltip.text}</p>
        </div>
      )}
    </>
  );
}

// ── Course Progress Card ──────────────────────────────────────────────────────
function CourseProgressCard({ enrollment }: { enrollment: ProfileEnrollment }) {
  const [expanded, setExpanded] = useState(false);

  const enrolledDate = new Date(enrollment.enrolledAt).toLocaleDateString(
    "en-US",
    {
      month: "short",
      day: "numeric",
      year: "numeric",
    },
  );
  const batchStarted = enrollment.batchStartDate
    ? new Date(enrollment.batchStartDate).toLocaleDateString("en-US", {
        month: "short",
        day: "numeric",
        year: "numeric",
      })
    : null;

  return (
    <div className="rounded-xl border border-border bg-surface-1 p-5">
      <div className="flex items-start gap-4">
        <div className="relative shrink-0">
          <CircularProgress percent={enrollment.progressPercent} size={80} />
          <div className="absolute inset-0 flex items-center justify-center">
            <span className="text-xs font-bold text-foreground">
              {Math.round(enrollment.progressPercent)}%
            </span>
          </div>
        </div>
        <div className="flex-1 min-w-0">
          {/* Cohort name + status */}
          <div className="flex flex-wrap items-center gap-2 mb-1">
            {enrollment.cohortIcon && (
              <span className="text-xl">{enrollment.cohortIcon}</span>
            )}
            <h3 className="font-semibold text-foreground text-base leading-snug">
              {enrollment.cohortName}
            </h3>
            <span
              className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                enrollment.status === "active"
                  ? "bg-green-500/15 text-green-400"
                  : enrollment.status === "completed"
                    ? "bg-blue-500/15 text-blue-400"
                    : "bg-surface-3 text-muted"
              }`}
            >
              {enrollment.status.charAt(0).toUpperCase() +
                enrollment.status.slice(1)}
            </span>
          </div>
          {/* Batch + dates */}
          <div className="flex flex-wrap items-center gap-x-3 gap-y-0.5 mb-2">
            {enrollment.batchName && (
              <span className="text-xs text-muted">
                Batch: {enrollment.batchName}
                {batchStarted && ` · Started ${batchStarted}`}
              </span>
            )}
            <span className="text-xs text-muted">Enrolled {enrolledDate}</span>
          </div>
          {/* Lesson count + progress bar */}
          <div className="flex items-center gap-4 text-sm mb-2">
            <span className="text-muted">
              {enrollment.lessonsCompleted}/{enrollment.totalLessons} Lessons
            </span>
          </div>
          <div className="h-1.5 bg-surface-3 rounded-full overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-emerald-600 to-emerald-400 rounded-full"
              style={{
                width: `${enrollment.progressPercent}%`,
                transition: "width 1s ease-out",
              }}
            />
          </div>
        </div>
      </div>
      <button
        onClick={() => setExpanded((e) => !e)}
        className="flex items-center gap-1 mt-4 text-xs text-muted hover:text-foreground transition-colors"
      >
        <ChevronDown
          className={`w-3.5 h-3.5 transition-transform duration-200 ${expanded ? "rotate-180" : ""}`}
        />
        {expanded ? "Hide modules" : "View modules"}
      </button>
      <AnimatePresence initial={false}>
        {expanded && (
          <motion.div
            key="modules"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <div className="mt-4 space-y-3">
              {enrollment.modules.map((mod) => {
                const pct =
                  mod.totalLessons > 0
                    ? (mod.lessonsCompleted / mod.totalLessons) * 100
                    : 0;
                return (
                  <div key={mod.id} className="bg-surface-2 rounded-xl p-4">
                    <div className="flex items-center justify-between mb-1.5">
                      <span className="text-sm font-medium text-foreground truncate mr-2">
                        {mod.title}
                      </span>
                      <span className="text-xs text-muted shrink-0">
                        {mod.lessonsCompleted}/{mod.totalLessons}
                      </span>
                    </div>
                    <div className="h-1 bg-surface-3 rounded-full overflow-hidden mb-3">
                      <div
                        className="h-full bg-emerald-600 rounded-full"
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                    <div className="space-y-1.5">
                      {mod.lessons.map((lesson) => (
                        <div
                          key={lesson.id}
                          className="flex items-center gap-2 text-xs"
                        >
                          {lesson.completed ? (
                            <div className="w-3.5 h-3.5 rounded-full bg-emerald-500/20 flex items-center justify-center shrink-0">
                              <Check className="w-2.5 h-2.5 text-emerald-400" />
                            </div>
                          ) : (
                            <div className="w-3.5 h-3.5 rounded-full border border-border/60 shrink-0" />
                          )}
                          <span
                            className={`truncate ${lesson.completed ? "text-muted" : "text-muted/60"}`}
                          >
                            {lesson.title}
                          </span>
                          <span className="ml-auto shrink-0 text-[10px] px-1.5 py-0.5 rounded-full bg-surface-3 text-muted">
                            {lesson.lessonType}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                );
              })}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}


// ── Overview Tab ──────────────────────────────────────────────────────────────
function Overview({
  profile,
  onEditProfile,
}: {
  profile: ProfileData;
  onEditProfile: () => void;
}) {
  const [range, setRange] = useState<"3m" | "6m" | "1y">("1y");
  const { user, stats, enrollments, activityHeatmap, badges } = profile;
  const [showSubmitModal, setShowSubmitModal] = useState(false);

  const joinDate = new Date(user.dateJoined).toLocaleDateString("en-US", {
    month: "long",
    year: "numeric",
  });

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
      {/* ─── Left column ─── */}
      <div className="lg:col-span-1 space-y-6">
        {/* Profile card */}
        <div className="rounded-2xl border border-border bg-surface-1 overflow-hidden">
          {/* Banner */}
          <div className="h-24 bg-gradient-to-r from-primary/40 to-purple-600/40 relative" />
          {/* Avatar row */}
          <div className="px-5 pb-5">
            <div className="relative z-10 flex items-end justify-between -mt-12 mb-4">
              {user.avatar ? (
                <img
                  src={user.avatar}
                  alt={user.name}
                  className="w-20 h-20 rounded-full object-cover border-4 border-surface-1 shadow-xl"
                />
              ) : (
                <div className="w-20 h-20 rounded-full border-4 border-surface-1 shadow-xl bg-gradient-to-br from-primary to-purple-600 flex items-center justify-center">
                  <span className="text-2xl font-bold text-white">
                    {getInitials(user.name)}
                  </span>
                </div>
              )}
              <button
                onClick={onEditProfile}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-border bg-surface-2 text-xs font-medium text-foreground hover:bg-surface-3 transition-colors mt-1.5 mb-1"
              >
                <Edit2 className="w-3 h-3" />
                Edit Profile
              </button>
            </div>
            <h2 className="text-lg font-bold text-foreground">{user.name}</h2>
            <p className="text-sm text-muted mb-3">{user.email}</p>
            {user.bio && (
              <p className="text-sm text-muted mb-3 leading-relaxed">
                {user.bio}
              </p>
            )}
            <div className="space-y-1.5 text-sm text-muted">
              <p className="flex items-center gap-2">
                <Calendar className="w-3.5 h-3.5 shrink-0" />
                Joined {joinDate}
              </p>
              {user.location && (
                <p className="flex items-center gap-2">
                  <MapPin className="w-3.5 h-3.5 shrink-0" />
                  {user.location}
                </p>
              )}
            </div>
            {/* Social links — only shown if user has set them */}
            {(user.linkedinUrl || user.githubUrl || user.websiteUrl) && (
              <div className="mt-3 pt-3 border-t border-border/50 space-y-1.5 text-sm">
                {user.linkedinUrl && (
                  <a
                    href={user.linkedinUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center gap-2 text-blue-400 hover:text-blue-300 transition-colors truncate"
                  >
                    <LinkedinIcon className="w-3.5 h-3.5 shrink-0" />
                    <span className="truncate">
                      {user.linkedinUrl
                        .replace(/^https?:\/\/(www\.)?linkedin\.com\/in\//, "")
                        .replace(/\/$/, "")}
                    </span>
                  </a>
                )}
                {user.githubUrl && (
                  <a
                    href={user.githubUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center gap-2 text-muted hover:text-foreground transition-colors truncate"
                  >
                    <GithubIcon className="w-3.5 h-3.5 shrink-0" />
                    <span className="truncate">
                      {user.githubUrl
                        .replace(/^https?:\/\/(www\.)?github\.com\//, "")
                        .replace(/\/$/, "")}
                    </span>
                  </a>
                )}
                {user.websiteUrl && (
                  <a
                    href={user.websiteUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center gap-2 text-muted hover:text-foreground transition-colors truncate"
                  >
                    <Globe className="w-3.5 h-3.5 shrink-0" />
                    <span className="truncate">
                      {user.websiteUrl
                        .replace(/^https?:\/\/(www\.)?/, "")
                        .replace(/\/$/, "")}
                    </span>
                  </a>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Stat mini-cards 2×2 */}
        <div className="grid grid-cols-2 gap-3">
          <MiniStat
            icon={<CheckCircle2 className="w-4 h-4 text-green-400" />}
            iconBg="bg-green-500/10"
            value={String(stats.lessonsCompleted)}
            label="Lessons"
          />
          <MiniStat
            icon={<Flame className="w-4 h-4 text-orange-400" />}
            iconBg="bg-orange-500/10"
            value={String(stats.currentStreak)}
            label="Day Streak"
          />
          <MiniStat
            icon={<Target className="w-4 h-4 text-blue-400" />}
            iconBg="bg-blue-500/10"
            value={String(stats.totalActiveDays)}
            label="Active Days"
          />
          <MiniStat
            icon={<Trophy className="w-4 h-4 text-yellow-400" />}
            iconBg="bg-yellow-500/10"
            value={stats.totalMcqAttempts > 0 ? `${stats.mcqAccuracy}%` : "N/A"}
            label="Accuracy"
          />
        </div>

        {/* Project Showcase widget */}
        <div className="rounded-2xl border border-border bg-surface-1 p-5">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <h3 className="text-sm font-semibold text-foreground">
                Project Showcase
              </h3>
              <Link
                to="/showcase"
                className="text-muted hover:text-foreground transition-colors"
              >
                <ExternalLink className="w-3.5 h-3.5" />
              </Link>
            </div>
            <button
              onClick={() => setShowSubmitModal(true)}
              className="w-6 h-6 rounded-md border border-border bg-surface-2 flex items-center justify-center hover:bg-surface-3 transition-colors"
              title="Add Project"
            >
              <Plus className="w-3.5 h-3.5 text-muted" />
            </button>
          </div>
          <div className="rounded-xl border border-dashed border-border/50 p-6 text-center">
            <Code2 className="w-8 h-8 text-muted mx-auto mb-2" />
            <p className="text-xs text-muted mb-4">
              Add your best work to show off your skills
            </p>
            <button
              onClick={() => setShowSubmitModal(true)}
              className="px-4 py-1.5 rounded-lg bg-surface-2 border border-border text-sm font-medium text-foreground hover:bg-surface-3 transition-colors"
            >
              Add Project
            </button>
          </div>
        </div>
      </div>

      {/* ─── Right column ─── */}
      <div className="lg:col-span-2 space-y-6">
        {/* My Learning Journey */}
        {enrollments.length > 0 && (
          <div>
            <h2 className="text-base font-semibold text-foreground mb-4">
              My Learning Journey
            </h2>
            <div className="space-y-4">
              {enrollments.map((e) => (
                <CourseProgressCard key={e.cohortSlug} enrollment={e} />
              ))}
            </div>
          </div>
        )}

        {enrollments.length === 0 && (
          <div className="rounded-xl border border-border bg-surface-1 p-10 text-center">
            <p className="text-4xl mb-3">📚</p>
            <p className="text-foreground font-semibold mb-1">
              No enrollments yet
            </p>
            <p className="text-muted text-sm mb-5">
              Enroll in a course to track your progress here.
            </p>
            <Link to="/#cohorts">
              <button className="px-4 py-2 rounded-xl bg-primary text-white text-sm font-semibold hover:bg-primary/90 transition-colors">
                Explore Courses
              </button>
            </Link>
          </div>
        )}

        {/* Activity Heatmap */}
        <div className="rounded-xl border border-border bg-surface-1 p-5">
          <div className="flex items-center justify-end mb-2">
            <select
              value={range}
              onChange={(e) => setRange(e.target.value as "3m" | "6m" | "1y")}
              className="text-xs px-2.5 py-1.5 rounded-lg bg-surface-2 border border-border text-muted focus:outline-none focus:ring-1 focus:ring-primary/40"
            >
              <option value="3m">Last 3 Months</option>
              <option value="6m">Last 6 Months</option>
              <option value="1y">Last 1 Year</option>
            </select>
          </div>
          <ActivityHeatmap data={activityHeatmap} range={range} />
        </div>

        {/* Badges & Achievements */}
        <div>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-foreground">
              Badges &amp; Achievements
            </h2>
            <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-primary/10 text-primary">
              {badges.filter((b) => b.unlocked).length} / {badges.length}{" "}
              Unlocked
            </span>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            {badges.map((badge) => (
              <BadgeCard key={badge.id} badge={badge} />
            ))}
          </div>
        </div>
      </div>

      {/* Submit modal */}
      <AnimatePresence>
        {showSubmitModal && (
          <SubmitModal
            onClose={() => setShowSubmitModal(false)}
            onSuccess={() => setShowSubmitModal(false)}
          />
        )}
      </AnimatePresence>
    </div>
  );
}

// ── Settings Tab ──────────────────────────────────────────────────────────────
function Settings({
  profile,
  onSaved,
  onCancel,
}: {
  profile: ProfileData;
  onSaved: (updated: ProfileData["user"]) => void;
  onCancel: () => void;
}) {
  const toast = useToast();
  const [form, setForm] = useState({
    name: profile.user.name,
    phone: profile.user.phone,
    location: profile.user.location,
    bio: profile.user.bio,
    linkedinUrl: profile.user.linkedinUrl,
    githubUrl: profile.user.githubUrl,
    websiteUrl: profile.user.websiteUrl,
  });
  const [isSaving, setIsSaving] = useState(false);
  const [sessions, setSessions] = useState<Array<{ id: number; device: string; userAgent: string; lastSeenAt: string }>>([]);
  const [isRevoking, setIsRevoking] = useState(false);

  const loadSessions = useCallback(async () => {
    try {
      const result = await api.fetchSessions();
      setSessions(result.sessions);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Couldn't load sessions");
    }
  }, [toast]);

  useEffect(() => { void loadSessions(); }, [loadSessions]);

  const revokeSession = async (id: number) => {
    setIsRevoking(true);
    try {
      await api.revokeSession(id);
      setSessions((current) => current.filter((session) => session.id !== id));
      toast.success("Session revoked");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Couldn't revoke session");
    } finally { setIsRevoking(false); }
  };

  const revokeAllSessions = async () => {
    if (!window.confirm("Log out all devices? You will need to sign in again.")) return;
    setIsRevoking(true);
    try {
      await api.revokeAllSessions();
      setSessions([]);
      toast.success("All sessions revoked. Sign in again to continue.");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Couldn't revoke sessions");
    } finally { setIsRevoking(false); }
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setIsSaving(true);
    try {
      const result = await api.updateProfile(form);
      track(AnalyticsEvent.PROFILE_UPDATED, { fields: Object.keys(form) });
      onSaved(result.user);
      toast.success("Profile saved!");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to save");
    } finally {
      setIsSaving(false);
    }
  };

  const initials = getInitials(profile.user.name);

  return (
    <div className="max-w-3xl mx-auto">
      <div className="rounded-2xl border border-border bg-surface-1 overflow-hidden">
        <div className="p-6 border-b border-border">
          <h2 className="text-xl font-bold text-foreground">
            Profile Settings
          </h2>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-6">
          <section className="rounded-xl border border-border bg-surface-2 p-4 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="font-semibold text-foreground">Active sessions</h3>
                <p className="text-xs text-muted mt-1">Review devices signed in to your account.</p>
              </div>
              <button type="button" onClick={revokeAllSessions} disabled={isRevoking || sessions.length === 0}
                className="px-3 py-2 rounded-lg border border-red-500/40 text-red-500 text-sm font-semibold hover:bg-red-500/10 disabled:opacity-50">
                Log out everywhere
              </button>
            </div>
            {sessions.length === 0 ? <p className="text-sm text-muted">No active sessions.</p> : sessions.map((session) => (
              <div key={session.id} className="flex items-center justify-between gap-4 border-t border-border pt-3">
                <div className="min-w-0">
                  <p className="text-sm font-medium text-foreground">{session.device}</p>
                  <p className="text-xs text-muted">Last active {new Date(session.lastSeenAt).toLocaleString()}</p>
                </div>
                <button type="button" onClick={() => void revokeSession(session.id)} disabled={isRevoking}
                  className="text-sm font-semibold text-red-500 hover:underline disabled:opacity-50">Revoke</button>
              </div>
            ))}
          </section>
          {/* Avatar section */}
          <div className="flex items-center gap-5 pb-6 border-b border-border">
            {profile.user.avatar ? (
              <img
                src={profile.user.avatar}
                alt={profile.user.name}
                className="w-16 h-16 rounded-full object-cover ring-4 ring-surface-3"
              />
            ) : (
              <div className="w-16 h-16 rounded-full bg-gradient-to-br from-primary to-purple-600 flex items-center justify-center ring-4 ring-surface-3">
                <span className="text-xl font-bold text-white">{initials}</span>
              </div>
            )}
            <div>
              <p className="text-sm font-semibold text-foreground mb-0.5">
                Profile Picture
              </p>
              <p className="text-xs text-muted">
                Your avatar is shown across the platform.
              </p>
            </div>
          </div>

          {/* Form fields 2-col grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Full Name */}
            <div>
              <label
                htmlFor="name-input"
                className="block text-sm font-medium text-foreground mb-1.5"
              >
                Full Name
              </label>
              <input
                id="name-input"
                type="text"
                value={form.name}
                onChange={(e) =>
                  setForm((f) => ({ ...f, name: e.target.value }))
                }
                placeholder="Your name"
                required
                className="w-full px-3 py-2.5 rounded-lg bg-surface-2 border border-border text-foreground text-sm focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary placeholder:text-muted transition-colors"
              />
            </div>

            {/* Email — disabled */}
            <div>
              <label
                htmlFor="email-input"
                className="block text-sm font-medium text-foreground mb-1.5"
              >
                Email Address
              </label>
              <input
                id="email-input"
                type="text"
                value={profile.user.email}
                disabled
                className="w-full px-3 py-2.5 rounded-lg bg-surface-2 border border-border text-muted text-sm cursor-not-allowed opacity-60"
              />
              <p className="mt-1 text-xs text-muted">Email cannot be changed</p>
            </div>

            {/* Phone */}
            <div>
              <label
                htmlFor="phone-input"
                className="block text-sm font-medium text-foreground mb-1.5"
              >
                Phone Number
              </label>
              <input
                id="phone-input"
                type="tel"
                value={form.phone}
                onChange={(e) =>
                  setForm((f) => ({ ...f, phone: e.target.value }))
                }
                placeholder="+1 (555) 000-0000"
                className="w-full px-3 py-2.5 rounded-lg bg-surface-2 border border-border text-foreground text-sm focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary placeholder:text-muted transition-colors"
              />
            </div>

            {/* Location */}
            <div>
              <label
                htmlFor="location-input"
                className="block text-sm font-medium text-foreground mb-1.5"
              >
                Location
              </label>
              <input
                id="location-input"
                type="text"
                value={form.location}
                onChange={(e) =>
                  setForm((f) => ({ ...f, location: e.target.value }))
                }
                placeholder="City, Country"
                className="w-full px-3 py-2.5 rounded-lg bg-surface-2 border border-border text-foreground text-sm focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary placeholder:text-muted transition-colors"
              />
            </div>
          </div>

          {/* Bio */}
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label
                htmlFor="bio-input"
                className="text-sm font-medium text-foreground"
              >
                Bio
              </label>
              <span className="text-xs text-muted">{form.bio.length}/160</span>
            </div>
            <textarea
              id="bio-input"
              value={form.bio}
              onChange={(e) =>
                setForm((f) => ({ ...f, bio: e.target.value.slice(0, 160) }))
              }
              placeholder="Tell us a little bit about yourself and your goals..."
              rows={4}
              className="w-full px-3 py-2.5 rounded-lg bg-surface-2 border border-border text-foreground text-sm resize-none min-h-[100px] focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary placeholder:text-muted transition-colors"
            />
          </div>

          {/* Social Links */}
          <div>
            <h3 className="text-sm font-semibold text-foreground mb-3">
              Social Links
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {/* LinkedIn */}
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <LinkedinIcon className="w-4 h-4 text-muted" />
                </div>
                <input
                  id="linkedin"
                  type="text"
                  value={form.linkedinUrl}
                  onChange={(e) =>
                    setForm((f) => ({ ...f, linkedinUrl: e.target.value }))
                  }
                  placeholder="LinkedIn Profile URL"
                  className="w-full pl-10 pr-3 py-2.5 rounded-lg bg-surface-2 border border-border text-foreground text-sm focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary placeholder:text-muted transition-colors"
                />
              </div>

              {/* GitHub */}
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <GithubIcon className="w-4 h-4 text-muted" />
                </div>
                <input
                  id="github"
                  type="text"
                  value={form.githubUrl}
                  onChange={(e) =>
                    setForm((f) => ({ ...f, githubUrl: e.target.value }))
                  }
                  placeholder="GitHub Profile URL"
                  className="w-full pl-10 pr-3 py-2.5 rounded-lg bg-surface-2 border border-border text-foreground text-sm focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary placeholder:text-muted transition-colors"
                />
              </div>

              {/* Website */}
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <Globe className="w-4 h-4 text-muted" />
                </div>
                <input
                  id="website"
                  type="text"
                  value={form.websiteUrl}
                  onChange={(e) =>
                    setForm((f) => ({ ...f, websiteUrl: e.target.value }))
                  }
                  placeholder="Personal Website URL"
                  className="w-full pl-10 pr-3 py-2.5 rounded-lg bg-surface-2 border border-border text-foreground text-sm focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary placeholder:text-muted transition-colors"
                />
              </div>
            </div>
          </div>

          {/* Actions */}
          <div className="flex items-center justify-end gap-3 pt-2 border-t border-border">
            <button
              type="button"
              onClick={onCancel}
              className="px-5 py-2.5 rounded-xl border border-border text-foreground text-sm font-semibold hover:bg-surface-2 transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSaving}
              className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-primary text-white text-sm font-semibold hover:bg-primary/90 transition-colors disabled:opacity-60"
            >
              {isSaving && <Loader2 className="w-4 h-4 animate-spin" />}
              {isSaving ? "Saving..." : "Save Changes"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

// ── Meta ──────────────────────────────────────────────────────────────────────
export function meta() {
  return [
    { title: "Profile — AlgoUniversity" },
    { name: "description", content: "Your learning profile and progress." },
  ];
}

// ── Seen badges key ───────────────────────────────────────────────────────────
const SEEN_BADGES_KEY = "algoquest_seen_badges";

// ── Main export ───────────────────────────────────────────────────────────────
export default function Profile() {
  const { isAuthenticated, isLoading: authLoading } = useAuth();
  const navigate = useNavigate();
  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"overview" | "settings">(
    "overview",
  );
  const [runConfetti, setRunConfetti] = useState(false);

  useEffect(() => {
    if (!authLoading && !isAuthenticated) navigate("/signin?redirect=/profile");
  }, [authLoading, isAuthenticated, navigate]);

  const checkAndFireConfetti = useCallback((data: ProfileData) => {
    const unlockedIds = data.badges.filter((b) => b.unlocked).map((b) => b.id);
    if (unlockedIds.length === 0) return;
    const raw = localStorage.getItem(SEEN_BADGES_KEY) ?? "";
    const seen = new Set(raw ? raw.split(",") : []);
    const hasNew = unlockedIds.some((id) => !seen.has(id));
    if (hasNew) {
      setRunConfetti(true);
      localStorage.setItem(SEEN_BADGES_KEY, unlockedIds.join(","));
      setTimeout(() => setRunConfetti(false), 5000);
    }
  }, []);

  useEffect(() => {
    if (!isAuthenticated) return;
    api
      .fetchProfile()
      .then((data) => {
        setProfile(data);
        checkAndFireConfetti(data);
      })
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Failed to load profile"),
      )
      .finally(() => setIsLoading(false));
  }, [isAuthenticated, checkAndFireConfetti]);

  if (authLoading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  if (!isAuthenticated) return null;

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <ConfettiCanvas run={runConfetti} />
      <StickyHeader alwaysVisible urgencyText="" />

      <main className="flex-1 mt-20 p-6 md:p-8 max-w-7xl mx-auto w-full">
        {/* Header row: title + tab switcher */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8">
          <h1 className="text-2xl font-bold text-foreground">Your Profile</h1>
          <div className="flex gap-1 bg-surface-1 border border-border rounded-lg p-1 w-fit">
            {(["overview", "settings"] as const).map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={`px-5 py-1.5 rounded-md text-sm font-medium capitalize transition-all ${
                  activeTab === tab
                    ? "bg-surface-3 text-foreground shadow-sm"
                    : "text-muted hover:text-foreground"
                }`}
              >
                {tab.charAt(0).toUpperCase() + tab.slice(1)}
              </button>
            ))}
          </div>
        </div>

        {/* Content */}
        {isLoading ? (
          <div className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
              <div className="space-y-6">
                <Skeleton className="h-64" />
                <div className="grid grid-cols-2 gap-3">
                  {Array.from({ length: 4 }).map((_, i) => (
                    <Skeleton key={i} className="h-24" />
                  ))}
                </div>
              </div>
              <div className="lg:col-span-2 space-y-6">
                <Skeleton className="h-40" />
                <Skeleton className="h-52" />
                <Skeleton className="h-64" />
              </div>
            </div>
          </div>
        ) : error ? (
          <div className="rounded-2xl border border-border bg-surface-1 p-12 text-center max-w-sm mx-auto">
            <p className="text-4xl mb-4">⚠️</p>
            <p className="text-foreground font-semibold mb-2">
              Couldn't load your profile
            </p>
            <p className="text-muted text-sm mb-6">{error}</p>
            <button
              onClick={() => window.location.reload()}
              className="px-5 py-2.5 rounded-xl bg-primary text-white text-sm font-semibold hover:bg-primary/90 transition-colors"
            >
              Try Again
            </button>
          </div>
        ) : profile ? (
          <AnimatePresence mode="wait">
            {activeTab === "overview" ? (
              <motion.div
                key="overview"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                transition={{ duration: 0.15 }}
              >
                <Overview
                  profile={profile}
                  onEditProfile={() => setActiveTab("settings")}
                />
              </motion.div>
            ) : (
              <motion.div
                key="settings"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                transition={{ duration: 0.15 }}
              >
                <Settings
                  profile={profile}
                  onSaved={(updated) =>
                    setProfile((p) => (p ? { ...p, user: updated } : p))
                  }
                  onCancel={() => setActiveTab("overview")}
                />
              </motion.div>
            )}
          </AnimatePresence>
        ) : null}
      </main>
    </div>
  );
}
