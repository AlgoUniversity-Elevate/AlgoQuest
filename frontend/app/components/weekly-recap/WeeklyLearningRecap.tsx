"use client";

import { useRef, useState } from "react";
import { motion } from "motion/react";
import { ArrowRight, Loader2, RefreshCw, Sparkles, Target, TrendingUp } from "lucide-react";
import { useReducedMotion } from "~/components/animations";
import { useWeeklyRecap } from "~/hooks/useWeeklyRecap";
import { WeeklyLearningRecapDialog } from "./WeeklyLearningRecapDialog";

/**
 * The compact Weekly Learning Recap card for the Profile page.
 *
 * Five states, entirely backend-driven via recap.aiState — this component
 * never infers "is this stale, should I regenerate" itself, it only
 * decides how to RENDER whatever state the backend already computed (see
 * progress.weekly_recap_store.compute_ai_state):
 *   no_insight  -> nothing generated yet for the current week
 *   generating  -> a generation request is in flight (a purely client-side
 *                  flag — useWeeklyRecap's isGenerating — since the POST is
 *                  synchronous; there's no separate server-side push to
 *                  listen for)
 *   current     -> a fresh, non-stale insight — same focusArea/headline
 *                  branching this card has always used
 *   stale       -> the insight exists but deterministic evidence has moved
 *                  on since it was generated — never silently regenerated,
 *                  the student must ask for a refresh
 *   failed      -> the last generation attempt didn't succeed
 *
 * By design, this card shows exactly ONE interpreted insight — never the
 * raw weekly numbers (lessons/quizzes/streak/active days), since those
 * already live in the Profile stat tiles a few inches above this card.
 *
 * Interaction shape: a `<button>` can't contain another `<button>`, and
 * every state except "current" needs an action (Generate/Refresh/Try
 * Again) distinct from "open the dialog" — so the shell is a plain div
 * with two sibling buttons: the upper content always opens the dialog (a
 * student can inspect any state's detail, not just "current"), and the CTA
 * row performs the state's specific action (or also opens the dialog, for
 * "current" — the same single action this card has always had).
 */

const SHELL_CLASSNAME =
  "group relative w-full rounded-2xl border border-border bg-surface-1 p-5 transition-colors duration-200 hover:border-primary/30";

const FOCUS_RING =
  "focus:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-background rounded-xl";

function CompactSkeleton() {
  return (
    <div className="rounded-2xl border border-border bg-surface-1 p-5 space-y-3">
      <div className="h-3.5 w-32 rounded bg-surface-2 animate-pulse" />
      <div className="h-5 w-3/4 rounded bg-surface-2 animate-pulse" />
      <div className="h-3.5 w-full rounded bg-surface-2 animate-pulse" />
      <div className="h-3.5 w-2/3 rounded bg-surface-2 animate-pulse" />
    </div>
  );
}

export function WeeklyLearningRecap() {
  const { recap, isLoading, isGenerating, error, generateInsight } = useWeeklyRecap();
  const [isOpen, setIsOpen] = useState(false);
  const reducedMotion = useReducedMotion();
  const openTriggerRef = useRef<HTMLButtonElement>(null);

  // Restore focus to the button that opened the dialog once it closes,
  // instead of letting it fall back to <body> — keyboard/screen-reader
  // users should land back where they were, not lose their place.
  function handleClose() {
    setIsOpen(false);
    openTriggerRef.current?.focus();
  }

  if (isLoading) return <CompactSkeleton />;

  // Fail quietly — this is a supplementary widget on a page that's
  // otherwise fully usable, so an outage here shouldn't read as an error.
  if (error || !recap) {
    return (
      <div className={SHELL_CLASSNAME}>
        <div className="flex items-center gap-1.5 text-muted">
          <Sparkles className="w-3.5 h-3.5" />
          <h3 className="text-sm font-semibold">Weekly Learning</h3>
        </div>
        <p className="text-xs text-muted mt-2">
          Your weekly recap will be here the next time you check in.
        </p>
      </div>
    );
  }

  const ai = recap.aiInsights;
  // A request currently in flight takes visual priority over whatever
  // aiState the last successful GET returned — the backend has no separate
  // "generating" push to wait for here.
  const state = isGenerating ? "generating" : recap.aiState;

  function handleCtaClick() {
    if (state === "no_insight" || state === "stale" || state === "failed") {
      generateInsight();
      return;
    }
    setIsOpen(true);
  }

  const ctaLabel =
    state === "no_insight" ? "Generate Insight"
    : state === "stale" ? "Refresh Insight"
    : state === "failed" ? "Try Again"
    : "View Recap";

  return (
    <>
      <div className={SHELL_CLASSNAME}>
        <motion.button
          ref={openTriggerRef}
          type="button"
          onClick={() => setIsOpen(true)}
          whileHover={!reducedMotion ? { y: -2 } : undefined}
          whileTap={!reducedMotion ? { scale: 0.99 } : undefined}
          transition={{ type: "spring", stiffness: 340, damping: 26 }}
          className={`block w-full text-left ${FOCUS_RING}`}
        >
          <div className="flex items-center gap-1.5 text-sky-400">
            <Sparkles className="w-3.5 h-3.5" />
            <span className="text-xs font-semibold uppercase tracking-wide">Weekly Learning</span>
          </div>

          {state === "no_insight" && (
            <div className="mt-3">
              <p className="text-sm font-semibold text-foreground leading-snug">
                Your learning story is taking shape.
              </p>
              <p className="mt-1 text-xs text-muted leading-relaxed">
                Build up some quiz evidence to unlock your personalized insight.
              </p>
            </div>
          )}

          {state === "generating" && (
            <div className="mt-3">
              <p className="text-sm font-semibold text-foreground leading-snug">
                Analyzing your learning...
              </p>
              <p className="mt-1 text-xs text-muted leading-relaxed">
                Looking at your recent quiz performance and module trends.
              </p>
            </div>
          )}

          {state === "stale" && (
            <div className="mt-3">
              <p className="text-sm font-semibold text-foreground leading-snug">
                Your learning has changed.
              </p>
              <p className="mt-1 text-xs text-muted leading-relaxed">
                You've made new progress since your last insight.
              </p>
            </div>
          )}

          {state === "failed" && (
            <div className="mt-3">
              <p className="text-sm font-semibold text-foreground leading-snug">
                We couldn't fetch your current insight right now.
              </p>
              <p className="mt-1 text-xs text-muted leading-relaxed">
                Your learning progress is safe. Please try again later.
              </p>
            </div>
          )}

          {state === "current" && ai !== null && (
            ai.focusArea !== null ? (
              <div className="mt-3">
                <div className="flex items-center gap-1.5 text-accent">
                  <Target className="w-3.5 h-3.5" />
                  <span className="text-[11px] font-semibold uppercase tracking-wide">
                    Focus area
                  </span>
                </div>
                <p className="mt-1 text-base font-bold text-foreground leading-snug">
                  {ai.focusArea}
                </p>
                {ai.focusReason && (
                  <p className="mt-1 text-xs text-muted leading-relaxed line-clamp-2">
                    {ai.focusReason}
                  </p>
                )}
              </div>
            ) : (
              <div className="mt-3">
                <p className="text-sm font-semibold text-foreground leading-snug line-clamp-2">
                  {ai.headline}
                </p>
                <p className="mt-1 text-xs text-muted leading-relaxed line-clamp-2">
                  {ai.summary}
                </p>
                {ai.strongestArea && (
                  <div className="mt-2 inline-flex items-center gap-1 rounded-full bg-emerald-400/10 px-2 py-0.5 text-[11px] font-medium text-emerald-400">
                    <TrendingUp className="w-3 h-3" />
                    {ai.strongestArea}
                  </div>
                )}
              </div>
            )
          )}
        </motion.button>

        <button
          type="button"
          onClick={handleCtaClick}
          disabled={state === "generating"}
          className={`mt-4 flex items-center gap-1.5 text-xs font-semibold text-sky-400 disabled:opacity-60 disabled:cursor-default ${FOCUS_RING}`}
        >
          {state === "generating" ? (
            <>
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
              Generating…
            </>
          ) : (
            <>
              {(state === "stale" || state === "failed") && <RefreshCw className="w-3.5 h-3.5" />}
              {state === "no_insight" && <Sparkles className="w-3.5 h-3.5" />}
              {ctaLabel}
              <ArrowRight className="w-3.5 h-3.5 transition-transform group-hover:translate-x-0.5" />
            </>
          )}
        </button>
      </div>

      <WeeklyLearningRecapDialog
        isOpen={isOpen}
        onClose={handleClose}
        initialRecap={recap}
        onGenerate={generateInsight}
        isGenerating={isGenerating}
      />
    </>
  );
}
