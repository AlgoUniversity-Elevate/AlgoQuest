"use client";

import { useEffect, useRef, useState } from "react";
import { motion, AnimatePresence } from "motion/react";
import {
  X,
  Sparkles,
  ChevronLeft,
  ChevronRight,
  Trophy,
  Lightbulb,
  Rocket,
  TrendingUp,
  Target,
  Loader2,
  RefreshCw,
} from "lucide-react";
import { StaggerContainer, StaggerItem, useReducedMotion } from "~/components/animations";
import { api, type WeeklyRecap } from "~/lib/api";
import { BadgeSvgIcon, BADGE_RING, BADGE_GLOW, achievementName } from "~/lib/badges";
import { addDaysIso } from "~/lib/utils";

/**
 * The expanded Weekly Learning Recap. This is the INTERPRETATION layer —
 * it answers "what did this week mean, what should I focus on, what should
 * I do next" — not a second stats dashboard. The Profile page already
 * shows lessons/quizzes/streak/active days/badges; this dialog deliberately
 * never repeats those raw numbers. Sections only render when the backend
 * actually supports them (see aiInsights' nullable fields, Phase 5B) —
 * nothing here is a client-side guess about what the student's week meant.
 */

function formatWeekRange(weekStart: string, weekEnd: string): string {
  const start = new Date(`${weekStart}T00:00:00`);
  const end = new Date(`${weekEnd}T00:00:00`);
  const startLabel = start.toLocaleDateString("en-US", { month: "short", day: "numeric" });
  const endLabel = end.toLocaleDateString("en-US", { month: "short", day: "numeric" });
  return `${startLabel} – ${endLabel}, ${end.getFullYear()}`;
}

function relativeTime(iso: string): string {
  const diff = Date.now() - new Date(iso).getTime();
  const days = Math.floor(diff / 86400000);
  if (days <= 0) return "today";
  if (days === 1) return "yesterday";
  return `${days} days ago`;
}

function InsightSection({
  icon,
  label,
  children,
}: {
  icon: React.ReactNode;
  label: string;
  children: React.ReactNode;
}) {
  return (
    <div className="pt-5 border-t border-border/60 first:pt-0 first:border-t-0">
      <div className="flex items-center gap-2 mb-2 text-muted">
        {icon}
        <span className="text-[11px] font-semibold uppercase tracking-wide">{label}</span>
      </div>
      {children}
    </div>
  );
}

// The same small primary-action button style used elsewhere in the app
// (see profile.tsx's "Explore Courses"), sized down for use inside this
// panel rather than as a page-level CTA.
const CTA_BUTTON_CLASSNAME =
  "mt-4 inline-flex items-center gap-1.5 rounded-lg bg-primary px-3.5 py-2 text-xs font-semibold text-white transition-colors hover:bg-primary/90 disabled:opacity-60 disabled:cursor-default focus:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-surface-1";

export interface WeeklyLearningRecapDialogProps {
  isOpen: boolean;
  onClose: () => void;
  initialRecap: WeeklyRecap;
  /** Triggers a generate/refresh attempt for the CURRENT week — see
   * useWeeklyRecap.generateInsight. Never called for a historical week;
   * the CTA that would call it is simply not rendered in that case. */
  onGenerate: () => void;
  isGenerating: boolean;
}

export function WeeklyLearningRecapDialog({
  isOpen,
  onClose,
  initialRecap,
  onGenerate,
  isGenerating,
}: WeeklyLearningRecapDialogProps) {
  const reducedMotion = useReducedMotion();
  const panelRef = useRef<HTMLDivElement>(null);

  const [recap, setRecap] = useState<WeeklyRecap>(initialRecap);
  const [weekStart, setWeekStart] = useState<string | null>(null); // null = the current week (initialRecap)
  const [isNavLoading, setIsNavLoading] = useState(false);
  const [navError, setNavError] = useState<string | null>(null);

  const isCurrentWeek = weekStart === null;
  // The week being displayed/requested right now — computed from the nav
  // state, not from `recap`, so the header updates instantly on click
  // instead of lagging behind until the fetch resolves (and so a rapid
  // second click computes "one more week back" from the right place).
  const displayWeekStart = weekStart ?? initialRecap.weekStart;
  const displayWeekEnd = addDaysIso(displayWeekStart, 6);

  // Reset to the current week every time the dialog is (re)opened — and
  // never mutate initialRecap itself, so the compact card behind this
  // dialog always keeps showing the current week regardless of how far
  // back the student navigates in here.
  useEffect(() => {
    if (isOpen) {
      setRecap(initialRecap);
      setWeekStart(null);
      setNavError(null);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isOpen]);

  useEffect(() => {
    if (weekStart === null) return;
    let cancelled = false;
    setIsNavLoading(true);
    setNavError(null);
    // Historical weeks are already-persisted WeeklyRecap snapshots (Phase
    // 3) — this is a read of that stored data, never a client-side
    // recomputation of metrics.
    api
      .getWeeklyRecap(weekStart)
      .then((data) => {
        if (!cancelled) setRecap(data);
      })
      .catch(() => {
        if (!cancelled) setNavError("Couldn't load that week — please try again.");
      })
      .finally(() => {
        if (!cancelled) setIsNavLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [weekStart]);

  useEffect(() => {
    if (!isOpen) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose();
        return;
      }
      // Basic focus trap: wrap Tab/Shift+Tab within the panel's focusable
      // elements so keyboard users can never tab into the blurred, inert
      // background page while the dialog is open.
      if (e.key === "Tab") {
        const panel = panelRef.current;
        if (!panel) return;
        // Disabled buttons (e.g. "next week" while already on the current
        // week) match this selector but are skipped by real Tab navigation
        // — excluding them here too, otherwise `last` points at an element
        // that can never actually receive focus and the wrap never fires.
        const focusable = Array.from(
          panel.querySelectorAll<HTMLElement>(
            'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
          )
        ).filter((el) => !el.hasAttribute("disabled"));
        if (focusable.length === 0) return;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    };
    document.addEventListener("keydown", handleKeyDown);
    document.body.style.overflow = "hidden";
    panelRef.current?.focus();
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      document.body.style.overflow = "";
    };
  }, [isOpen, onClose]);

  function goToPreviousWeek() {
    setWeekStart(addDaysIso(displayWeekStart, -7));
  }

  function goToNextWeek() {
    if (isCurrentWeek) return;
    const nextIso = addDaysIso(displayWeekStart, 7);
    // initialRecap.weekStart is always "this week" — landing on or past it
    // means we're back to the current week, so drop the override entirely.
    if (nextIso >= initialRecap.weekStart) {
      setWeekStart(null);
    } else {
      setWeekStart(nextIso);
    }
  }

  const ai = recap.aiInsights;

  const panelTransition = reducedMotion
    ? { duration: 0.15 }
    : { duration: 0.32, ease: [0.16, 1, 0.3, 1] as const };

  return (
    <AnimatePresence>
      {isOpen && (
        <div className="fixed inset-0 z-[100] flex items-end sm:items-center justify-center sm:p-4">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="absolute inset-0 bg-black/70 backdrop-blur-sm"
            onClick={onClose}
            aria-hidden="true"
          />

          <motion.div
            ref={panelRef}
            role="dialog"
            aria-modal="true"
            aria-labelledby="weekly-recap-title"
            tabIndex={-1}
            initial={reducedMotion ? { opacity: 0 } : { opacity: 0, scale: 0.97, y: 16 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={reducedMotion ? { opacity: 0 } : { opacity: 0, scale: 0.97, y: 16 }}
            transition={panelTransition}
            className="relative w-full sm:max-w-lg max-h-[92vh] sm:max-h-[85vh] overflow-y-auto rounded-t-3xl sm:rounded-2xl border border-border bg-surface-1 shadow-2xl focus:outline-none"
          >
            <div className="px-5 sm:px-7 pt-6 pb-8">
              {/* Close button */}
              <button
                onClick={onClose}
                className="absolute right-5 top-6 sm:right-6 p-2 rounded-lg text-muted hover:text-foreground hover:bg-surface-2 transition-colors"
                aria-label="Close weekly recap"
              >
                <X className="w-5 h-5" />
              </button>

              {/*
                Keyed on the displayed week + loading state so navigating to
                a different week remounts the stagger sequence — otherwise
                StaggerContainer's useInView({ once: true }) has already
                fired from the initial open, and content that mounts later
                (after week navigation) would stay stuck at its hidden
                variant instead of animating in.
              */}
              <StaggerContainer key={`${displayWeekStart}-${isNavLoading}`} staggerDelay={0.08}>
                {/* Header */}
                <StaggerItem>
                  <div className="pr-10">
                    <div className="flex items-center gap-1.5 text-sky-400">
                      <Sparkles className="w-3.5 h-3.5" />
                      <span className="text-xs font-semibold uppercase tracking-wide">
                        Weekly Learning Recap
                      </span>
                    </div>
                    <h2
                      id="weekly-recap-title"
                      className="mt-1.5 text-lg sm:text-xl font-bold text-foreground"
                    >
                      Your week in learning
                    </h2>

                    {/* Week navigation */}
                    <div className="mt-2.5 flex items-center gap-3 text-sm">
                      <button
                        onClick={goToPreviousWeek}
                        disabled={isNavLoading}
                        aria-label="View previous week"
                        className="p-1 rounded-md text-muted hover:text-foreground hover:bg-surface-2 transition-colors disabled:opacity-40"
                      >
                        <ChevronLeft className="w-4 h-4" />
                      </button>
                      <span className="text-muted font-medium min-w-[9rem] text-center">
                        {formatWeekRange(displayWeekStart, displayWeekEnd)}
                      </span>
                      <button
                        onClick={goToNextWeek}
                        disabled={isNavLoading || isCurrentWeek}
                        aria-label="View next week"
                        className="p-1 rounded-md text-muted hover:text-foreground hover:bg-surface-2 transition-colors disabled:opacity-30 disabled:cursor-not-allowed"
                      >
                        <ChevronRight className="w-4 h-4" />
                      </button>
                      {isCurrentWeek && (
                        <span className="text-[11px] text-muted/70">(this week)</span>
                      )}
                    </div>
                  </div>
                </StaggerItem>

                {navError && (
                  <p className="mt-4 text-sm text-warning">{navError}</p>
                )}

                {isNavLoading ? (
                  <div className="mt-6 space-y-3" aria-hidden="true">
                    <div className="h-5 w-4/5 rounded bg-surface-2 animate-pulse" />
                    <div className="h-3.5 w-full rounded bg-surface-2 animate-pulse" />
                    <div className="h-3.5 w-2/3 rounded bg-surface-2 animate-pulse" />
                    <div className="h-16 w-full rounded-xl bg-surface-2 animate-pulse mt-4" />
                  </div>
                ) : (
                  <>
                    <StaggerItem>
                      <div className="mt-6 space-y-5">
                        {(() => {
                          // A request currently in flight takes visual
                          // priority over whatever aiState the last fetch
                          // returned — mirrors the compact card's own
                          // isGenerating-first precedence. Never applies to
                          // a historical week, since onGenerate can only
                          // ever act on the current week in the first
                          // place (see useWeeklyRecap.generateInsight).
                          const state = isCurrentWeek && isGenerating ? "generating" : recap.aiState;

                          if (state === "no_insight") {
                            return (
                              <div>
                                <p className="text-sm font-semibold text-foreground leading-snug">
                                  Your learning story is taking shape.
                                </p>
                                <p className="mt-1.5 text-sm text-muted leading-relaxed">
                                  Build up some quiz evidence to unlock your personalized insight.
                                </p>
                                {isCurrentWeek && (
                                  <button type="button" onClick={onGenerate} className={CTA_BUTTON_CLASSNAME}>
                                    <Sparkles className="w-3.5 h-3.5" />
                                    Generate Insight
                                  </button>
                                )}
                              </div>
                            );
                          }

                          if (state === "generating") {
                            return (
                              <div>
                                <p className="text-sm font-semibold text-foreground leading-snug">
                                  Analyzing your learning...
                                </p>
                                <p className="mt-1.5 text-sm text-muted leading-relaxed">
                                  Looking at your recent quiz performance and module trends.
                                </p>
                                <button type="button" disabled className={CTA_BUTTON_CLASSNAME}>
                                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                                  Generating…
                                </button>
                              </div>
                            );
                          }

                          if (state === "stale") {
                            return (
                              <div>
                                <p className="text-sm font-semibold text-foreground leading-snug">
                                  Your learning has changed.
                                </p>
                                <p className="mt-1.5 text-sm text-muted leading-relaxed">
                                  You've made new progress since your last insight.
                                </p>
                                <button type="button" onClick={onGenerate} className={CTA_BUTTON_CLASSNAME}>
                                  <RefreshCw className="w-3.5 h-3.5" />
                                  Refresh Insight
                                </button>
                              </div>
                            );
                          }

                          if (state === "failed") {
                            return (
                              <div>
                                <p className="text-sm font-semibold text-foreground leading-snug">
                                  We couldn't generate your insight right now.
                                </p>
                                <p className="mt-1.5 text-sm text-muted leading-relaxed">
                                  Your learning progress is safe.
                                  {isCurrentWeek && " Try again when you're ready."}
                                </p>
                                {isCurrentWeek && (
                                  <button type="button" onClick={onGenerate} className={CTA_BUTTON_CLASSNAME}>
                                    <RefreshCw className="w-3.5 h-3.5" />
                                    Try Again
                                  </button>
                                )}
                              </div>
                            );
                          }

                          // state === "current"
                          if (ai === null) return null; // defensive only; current implies ai is set
                          return (
                            <>
                              {/* Learning Coach quote */}
                              <div>
                                <p className="text-base font-bold text-foreground leading-snug">
                                  {ai.headline}
                                </p>
                                <p className="mt-1.5 text-sm text-muted leading-relaxed">
                                  {ai.summary}
                                </p>
                              </div>

                              {ai.strongestArea && (
                                <InsightSection
                                  icon={<TrendingUp className="w-3.5 h-3.5 text-emerald-400" />}
                                  label="Strength"
                                >
                                  <p className="text-sm font-semibold text-foreground">
                                    {ai.strongestArea}
                                  </p>
                                  <p className="mt-0.5 text-xs text-muted">
                                    Your strongest practiced area this week
                                  </p>
                                </InsightSection>
                              )}

                              {ai.focusArea && (
                                <InsightSection
                                  icon={<Target className="w-3.5 h-3.5 text-primary" />}
                                  label="Focus area"
                                >
                                  <p className="text-sm font-semibold text-foreground">
                                    {ai.focusArea}
                                  </p>
                                  {ai.focusReason && (
                                    <p className="mt-0.5 text-xs text-muted leading-relaxed">
                                      {ai.focusReason}
                                    </p>
                                  )}
                                </InsightSection>
                              )}

                              <InsightSection
                                icon={<Lightbulb className="w-3.5 h-3.5 text-yellow-400" />}
                                label="Recommendation"
                              >
                                <p className="text-sm text-foreground leading-relaxed">
                                  {ai.recommendation}
                                </p>
                              </InsightSection>

                              <InsightSection
                                icon={<Rocket className="w-3.5 h-3.5 text-primary" />}
                                label="Next week's goal"
                              >
                                <p className="text-sm text-foreground leading-relaxed">
                                  {ai.nextWeekGoal}
                                </p>
                              </InsightSection>
                            </>
                          );
                        })()}
                      </div>
                    </StaggerItem>

                    {/* Achievements — only when something was actually
                        unlocked in this specific week; never the full
                        Profile badge list. */}
                    {recap.achievements.length > 0 && (
                      <StaggerItem>
                        <div className="mt-6 pt-5 border-t border-border/60">
                          <div className="flex items-center gap-2 mb-3 text-muted">
                            <Trophy className="w-3.5 h-3.5 text-yellow-400" />
                            <span className="text-[11px] font-semibold uppercase tracking-wide">
                              Unlocked this week
                            </span>
                          </div>
                          <div className="flex flex-col gap-2">
                            {recap.achievements.map((achievement) => {
                              const ring = BADGE_RING[achievement.id] ?? "#10b981";
                              const glow = BADGE_GLOW[achievement.id] ?? "rgba(16,185,129,0.4)";
                              const name = achievementName(achievement.id);
                              return (
                                <div
                                  key={achievement.id}
                                  className="rounded-xl border border-white/10 bg-surface-2 p-3 flex items-center gap-3"
                                >
                                  <div
                                    className="w-9 h-9 shrink-0 rounded-full flex items-center justify-center"
                                    style={{
                                      background: `radial-gradient(circle at 60% 35%, ${glow} 0%, transparent 70%)`,
                                      boxShadow: `0 0 0 2px ${ring}55`,
                                    }}
                                  >
                                    <BadgeSvgIcon id={achievement.id} name={name} className="w-7 h-7" />
                                  </div>
                                  <div className="min-w-0">
                                    <p className="text-sm font-semibold text-foreground truncate">
                                      {name}
                                    </p>
                                    <p className="text-[11px] font-medium" style={{ color: ring }}>
                                      Unlocked {relativeTime(achievement.unlockedAt)}
                                    </p>
                                  </div>
                                </div>
                              );
                            })}
                          </div>
                        </div>
                      </StaggerItem>
                    )}
                  </>
                )}
              </StaggerContainer>
            </div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
}
