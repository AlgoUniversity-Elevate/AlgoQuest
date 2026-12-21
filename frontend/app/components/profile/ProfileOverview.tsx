// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useState, type ReactNode } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Link } from "react-router";
import {
  BookOpen, Flame, Calendar, Target, MapPin, Globe,
  LinkedinIcon, GithubIcon, Edit2, CheckCircle2, Plus,
  ExternalLink, Code2, Trophy,
  Check,
  ChevronDown,
} from "lucide-react";
import { SubmitModal } from "~/components/showcase/SubmitModal";
import { getInitials } from "~/routes/profile";
import { Button, Card, CardContent, Badge } from "~/components/ui";
import type { ProfileData, ProfileEnrollment } from "~/lib/api";
import { BadgeCard } from "./BadgesSection";
import { ActivityHeatmap } from "./ActivityHeatmap";

export function Skeleton({ className = "" }: { className?: string }) {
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
export function Overview({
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
