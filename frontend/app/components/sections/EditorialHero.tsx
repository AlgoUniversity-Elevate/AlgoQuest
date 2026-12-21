// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useRef } from "react";
import { useInView, motion } from "motion/react";
import { CheckCircle2 } from "lucide-react";

interface EditorialHeroProps {
  stats?: {
    totalEnrolled?: number;
    completionRate?: number;
    companiesHiring?: number;
    averageRating?: number;
  } | null;
}

export function EditorialHero({}: EditorialHeroProps) {
  const ref = useRef<HTMLElement>(null);
  const isInView = useInView(ref, { once: true, margin: "-80px" });

  return (
    <section
      ref={ref}
      className="relative bg-background overflow-hidden"
      id="hero"
      aria-label="Hero section"
    >
      {/* Aurora glow + masked grid */}
      <div className="hero-aurora absolute inset-0 pointer-events-none" aria-hidden="true" />
      <div className="hero-grid-mask absolute inset-0 pointer-events-none" aria-hidden="true" />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-20 pb-10 sm:pt-24 sm:pb-16 lg:pt-28 lg:pb-20">
        <div className="grid grid-cols-1 lg:grid-cols-[1.2fr_1fr] gap-12 xl:gap-16 items-center">

          {/* ── LEFT: Copy ── */}
          <div className="flex flex-col">
            {/* Eyebrow */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={isInView ? { opacity: 1, y: 0 } : {}}
              transition={{ duration: 0.5, ease: "easeOut" }}
            >
              <span className="editorial-eyebrow mb-6 block">
                Learn by Building, Together
              </span>
            </motion.div>

            {/* Main Heading */}
            <motion.h1
              className="font-serif text-5xl sm:text-6xl xl:text-[4.25rem] font-bold leading-[1.04] tracking-tight mb-6"
              initial={{ opacity: 0, y: 24 }}
              animate={isInView ? { opacity: 1, y: 0 } : {}}
              transition={{ duration: 0.55, delay: 0.08, ease: "easeOut" }}
            >
              <span className="text-foreground">Elevate Your Skills,</span>
              <br />
              <span className="hero-accent-text italic">Elevate Your</span>
              <br />
              <span className="hero-accent-text italic">Career</span>
            </motion.h1>

            {/* Sub-copy */}
            <motion.div
              className="mb-8 space-y-2 max-w-lg"
              initial={{ opacity: 0, y: 20 }}
              animate={isInView ? { opacity: 1, y: 0 } : {}}
              transition={{ duration: 0.5, delay: 0.18, ease: "easeOut" }}
            >
              <p className="text-foreground font-semibold text-lg sm:text-xl leading-snug">
                Learn in live cohorts &amp; self-paced courses.
              </p>
              <p className="text-muted text-base leading-relaxed">
                Get a{" "}
                <span className="text-primary font-medium">clearer route</span> from curious
                learner to confident builder—with real projects and people in your
                corner.
              </p>
            </motion.div>

            {/* CTA Buttons */}
            <motion.div
              className="flex flex-wrap gap-3 mb-7"
              initial={{ opacity: 0, y: 16 }}
              animate={isInView ? { opacity: 1, y: 0 } : {}}
              transition={{ duration: 0.5, delay: 0.26, ease: "easeOut" }}
            >
              <a
                href="#programs"
                className="hero-cta-primary inline-flex items-center gap-2 bg-primary hover:bg-primary-hover text-white font-semibold text-sm sm:text-base px-6 py-3.5 rounded-xl transition-all duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
              >
                Explore the cohorts <span className="hero-cta-arrow" aria-hidden="true">&#8594;</span>
              </a>
              <a
                href="#how-it-works"
                className="inline-flex items-center gap-1.5 text-foreground hover:text-primary text-sm sm:text-base font-semibold px-2 py-3 border-b border-border hover:border-primary transition-colors duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-primary rounded"
              >
                See how it works <span aria-hidden="true">&#8600;</span>
              </a>
            </motion.div>

            {/* Enrollment status */}
            <motion.div
              className="inline-flex items-center gap-2 self-start text-xs text-muted rounded-full border border-border bg-surface-1/60 px-3 py-1.5"
              initial={{ opacity: 0 }}
              animate={isInView ? { opacity: 1 } : {}}
              transition={{ duration: 0.4, delay: 0.36 }}
            >
              <CheckCircle2 size={13} className="text-muted-foreground flex-shrink-0" />
              <span>Cohort enrollment is currently closed.</span>
            </motion.div>
          </div>

          {/* ── RIGHT: Hero Visual ── */}
          <motion.div
            className="relative"
            initial={{ opacity: 0, x: 32 }}
            animate={isInView ? { opacity: 1, x: 0 } : {}}
            transition={{ duration: 0.6, delay: 0.2, ease: "easeOut" }}
          >
            {/* Glow behind card */}
            <div
              className="absolute -inset-6 -z-0 rounded-[2rem] blur-3xl opacity-60 pointer-events-none"
              style={{
                background:
                  "radial-gradient(60% 60% at 50% 50%, color-mix(in srgb, var(--color-primary) 35%, transparent), transparent 70%)",
              }}
              aria-hidden="true"
            />

            {/* "Make your next move" pill */}
            <div
              className="hero-float absolute -top-5 -right-2 z-20 w-[72px] h-[72px] rounded-full bg-primary flex items-center justify-center text-center text-white text-[10px] font-semibold leading-tight shadow-lg shadow-primary/30"
              aria-hidden="true"
            >
              Make<br />your<br />next<br />move.
            </div>

            {/* Floating chips */}
            <div
              className="hero-chip hero-float-delay absolute -bottom-5 right-6 z-20 flex items-center gap-2 rounded-full px-3 py-2 text-xs font-medium text-foreground"
              aria-hidden="true"
            >
              <span aria-hidden="true">🔥</span> 12-day streak
            </div>
            <div
              className="hero-chip hero-float absolute -bottom-5 left-6 z-20 flex items-center gap-2 rounded-full px-3 py-2 text-xs font-medium text-foreground"
              aria-hidden="true"
            >
              <span className="relative flex h-2 w-2">
                <span className="hero-ping absolute inline-flex h-full w-full rounded-full bg-success" />
                <span className="relative inline-flex h-2 w-2 rounded-full bg-success" />
              </span>
              Rank #4 on leaderboard
            </div>

            {/* Card */}
            <div className="hero-glow-card relative z-10 rounded-2xl overflow-hidden border border-border bg-card text-card-foreground">
              {/* Card header */}
              <div className="flex items-center justify-between px-4 py-3 border-b border-border bg-surface-1">
                <div className="flex gap-1.5" aria-hidden="true">
                  <span className="w-2.5 h-2.5 rounded-full bg-muted/40" />
                  <span className="w-2.5 h-2.5 rounded-full bg-muted/40" />
                  <span className="w-2.5 h-2.5 rounded-full bg-muted/40" />
                </div>
                <p className="text-[10px] uppercase tracking-widest text-muted">
                  Your Learning Map &middot; 01&ndash;03
                </p>
                <div className="w-12" aria-hidden="true" />
              </div>

              {/* Grid background body */}
              <div className="grid-bg p-6 min-h-[280px] sm:min-h-[300px]">
                <h2 className="font-serif text-2xl sm:text-3xl font-bold italic text-foreground mb-1">
                  Progress, in practice.
                </h2>
                <p className="text-[11px] uppercase tracking-widest text-muted mb-8">
                  A path from learning to making
                </p>

                {/* Journey timeline */}
                <div className="relative mb-8">
                  {/* Track line */}
                  <div className="absolute top-[10px] left-[10px] right-[10px] h-px bg-border" aria-hidden="true" />
                  <div className="flex justify-between relative">
                    {[
                      { label: "Learn", active: true },
                      { label: "Build", active: true },
                      { label: "Share", active: false },
                    ].map((step) => (
                      <div key={step.label} className="flex flex-col items-center gap-2">
                        <div
                          className={`w-5 h-5 rounded-full border-2 flex items-center justify-center z-10 relative ${
                            step.active
                              ? "bg-primary border-primary timeline-dot-active"
                              : "bg-surface-1 border-border"
                          }`}
                          aria-label={step.label}
                        >
                          {!step.active && (
                            <div className="w-2 h-2 rounded-full bg-muted" />
                          )}
                        </div>
                        <span className="text-[10px] text-muted">{step.label}</span>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Current task card */}
                <div className="bg-surface-2 border border-border rounded-xl p-4 space-y-2 shadow-sm">
                  <div className="flex items-center justify-between">
                    <p className="text-[10px] uppercase tracking-widest text-muted">This Week</p>
                    <p className="text-[10px] uppercase tracking-widest text-muted">Sprint 03</p>
                  </div>
                  <h3 className="text-foreground font-semibold text-base">Build something real</h3>
                  {/* Progress bar */}
                  <div className="relative h-1.5 bg-border rounded-full overflow-hidden">
                    <div
                      className="absolute top-0 left-0 h-full bg-primary rounded-full hero-progress-bar"
                      aria-hidden="true"
                    />
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] text-muted">Project momentum</span>
                    <span className="text-[10px] text-primary font-medium">Moving</span>
                  </div>
                </div>
              </div>
            </div>
          </motion.div>

        </div>
      </div>
    </section>
  );
}
