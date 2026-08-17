"use client";

import { useRef, useState } from "react";
import { motion } from "motion/react";
import { ArrowRight, Loader2, RefreshCw, Sparkles, Target, TrendingUp } from "lucide-react";
import { useReducedMotion } from "~/components/animations";
import { useWeeklyRecap } from "~/hooks/useWeeklyRecap";
import { WeeklyLearningRecapDialog } from "./WeeklyLearningRecapDialog";

/**
 * Compact Weekly Learning Recap card. Five states, driven entirely by
 * recap.aiState (see progress.weekly_recap_store.compute_ai_state) -- this
 * component only renders the backend's state, it never infers staleness
 * itself. "generating" is a client-only flag (isGenerating) since the POST
 * is synchronous, with no server push to listen for.
 *
 * Shows exactly one interpreted insight, never the raw weekly numbers --
 * those already live in the Profile stat tiles above this card.
 *
 * A `<button>` can't contain another `<button>`, so the shell is a div with
 * two sibling buttons: the content area always opens the dialog; the CTA
 * row performs the state's action (or also opens the dialog, for "current").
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

  // Restore focus to the trigger button so keyboard/screen-reader users
  // don't lose their place when the dialog closes.
  function handleClose() {
    setIsOpen(false);
    openTriggerRef.current?.focus();
  }

  if (isLoading) return <CompactSkeleton />;

  // Fail quietly -- a supplementary widget outage shouldn't read as a page error.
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
  // An in-flight request takes visual priority over the last GET's aiState.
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
