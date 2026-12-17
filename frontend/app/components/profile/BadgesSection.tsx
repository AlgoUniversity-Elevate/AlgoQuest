// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useEffect, useRef, useState } from "react";
import { motion } from "framer-motion";
import { Check, Lock } from "lucide-react";
import type { ProfileData } from "~/lib/api";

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
export function ConfettiCanvas({ run }: { run: boolean }) {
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
export function BadgeCard({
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
