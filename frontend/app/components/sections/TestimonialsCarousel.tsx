// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import { ScrollReveal } from "~/components/animations";
import { ChevronLeft, ChevronRight, Star } from "lucide-react";

interface Testimonial {
  quote: string;
  name: string;
  role: string;
  initials: string;
}

const TESTIMONIALS: Testimonial[] = [
  {
    quote:
      "Dev Season completely changed the way I approached development. Instead of just following tutorials, I actually built and shipped a working project using the MERN stack.",
    name: "Riya Sharma",
    role: "B.Tech CSE Student",
    initials: "RS",
  },
  {
    quote:
      "Before AlgoQuest, I knew React and Node separately but didn't know how everything fits together. Building the OJ project helped me understand the complete MERN architecture in practice.",
    name: "Aditya Verma",
    role: "Software Engineering Student",
    initials: "AV",
  },
  {
    quote:
      "The biggest difference was actually building something large. Working on the Online Judge taught me APIs, authentication, databases, frontend-backend integration and deployment in a way tutorials never did.",
    name: "Ananya Singh",
    role: "B.Tech CSE Student",
    initials: "AS",
  },
  {
    quote:
      "Dev Season gave me the confidence to work with the MERN stack from scratch. The mentor feedback and debugging sessions were what helped me understand why things actually work.",
    name: "Arjun Mehta",
    role: "Computer Science Student",
    initials: "AM",
  },
  {
    quote:
      "Working on a real Online Judge project made development feel much more practical. I learned how React, Node.js, Express and MongoDB come together to create a real product.",
    name: "Priya Nair",
    role: "B.Tech CSE Student",
    initials: "PN",
  },
];

const AUTOPLAY_MS = 5000;

export function TestimonialsCarousel() {
  const [current, setCurrent] = useState(0);
  const [paused, setPaused] = useState(false);
  const sectionRef = useRef<HTMLElement>(null);
  const total = TESTIMONIALS.length;

  const next = useCallback(() => setCurrent((c) => (c + 1) % total), [total]);
  const prev = useCallback(() => setCurrent((c) => (c - 1 + total) % total), [total]);

  useEffect(() => {
    if (paused) return;
    // Respect reduced-motion: no auto-rotation, manual controls still work
    if (typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return;
    const id = setInterval(next, AUTOPLAY_MS);
    return () => clearInterval(id);
  }, [paused, next]);

  const go = (fn: () => void) => () => {
    fn();
    setPaused(true);
  };

  // Keyboard navigation across carousel & controls
  useEffect(() => {
    const el = sectionRef.current;
    if (!el) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "ArrowLeft") {
        e.preventDefault();
        prev();
        setPaused(true);
      } else if (e.key === "ArrowRight") {
        e.preventDefault();
        next();
        setPaused(true);
      }
    };
    el.addEventListener("keydown", onKeyDown);
    return () => el.removeEventListener("keydown", onKeyDown);
  }, [prev, next]);

  const iconBtn =
    "w-8 h-8 rounded-full border border-border flex items-center justify-center text-muted hover:text-foreground hover:border-primary/40 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-primary";

  return (
    <section
      ref={sectionRef}
      className="bg-background py-12 sm:py-16 border-t border-border"
      aria-label="Student testimonials"
      aria-roledescription="carousel"
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
      onFocus={() => setPaused(true)}
      onBlur={() => setPaused(false)}
    >
      <div className="max-w-3xl mx-auto px-4 sm:px-6 text-center">

        {/* Header: one compact block */}
        <ScrollReveal>
          <span className="editorial-eyebrow mb-3 block">
            Learning Is Better With a Community
          </span>
          <h2 className="font-serif text-2xl sm:text-3xl font-bold text-foreground leading-tight">
            Real learners. Real progress.
          </h2>
          <p className="mt-3 inline-flex items-center gap-1.5 text-xs text-muted">
            <Star size={12} className="text-primary fill-primary" aria-hidden="true" />
            <span className="font-semibold text-foreground">4.6/5</span>
            <span>Average learner rating</span>
          </p>
        </ScrollReveal>

        {/* Slider. Slides share one grid cell and cross-fade, so the section
            height is fixed to the tallest quote and never jumps. */}
        <div
          className="mt-8 grid"
          aria-live={paused ? "polite" : "off"}
          aria-atomic="true"
          role="group"
          aria-label="Testimonials slider"
        >
          {TESTIMONIALS.map((t, i) => {
            const active = i === current;
            return (
              <figure
                key={t.name}
                className={`col-start-1 row-start-1 flex flex-col items-center justify-between transition-opacity duration-500 motion-reduce:transition-none ${
                  active ? "opacity-100" : "opacity-0 invisible"
                }`}
                aria-hidden={!active}
                role="group"
                aria-roledescription="slide"
                aria-label={`Testimonial from ${t.name}`}
              >
                <blockquote className="text-base sm:text-lg text-foreground leading-relaxed max-w-2xl">
                  &ldquo;{t.quote}&rdquo;
                </blockquote>
                <figcaption className="mt-5 flex items-center gap-3 text-left">
                  <span
                    className="w-8 h-8 rounded-full bg-primary/10 border border-primary/20 flex items-center justify-center text-primary text-[11px] font-bold flex-shrink-0"
                    aria-hidden="true"
                  >
                    {t.initials}
                  </span>
                  <span className="text-sm leading-tight">
                    <span className="block font-semibold text-foreground">{t.name}</span>
                    <span className="block text-xs text-muted">{t.role}</span>
                  </span>
                </figcaption>
              </figure>
            );
          })}
        </div>

        {/* Controls: arrows + dots in one row */}
        <div className="mt-6 flex items-center justify-center gap-4">
          <button type="button" onClick={go(prev)} className={iconBtn} aria-label="Previous testimonial">
            <ChevronLeft size={16} aria-hidden="true" />
          </button>
          <div className="flex items-center gap-2" aria-label="Slide navigation">
            {TESTIMONIALS.map((_, i) => (
              <button
                key={i}
                type="button"
                onClick={go(() => setCurrent(i))}
                className={`transition-all duration-300 rounded-full focus:outline-none focus-visible:ring-2 focus-visible:ring-primary ${
                  i === current ? "w-5 h-1.5 bg-primary" : "w-1.5 h-1.5 bg-border hover:bg-muted"
                }`}
                aria-label={`Go to testimonial ${i + 1}`}
                aria-current={i === current ? "true" : undefined}
              />
            ))}
          </div>
          <button type="button" onClick={go(next)} className={iconBtn} aria-label="Next testimonial">
            <ChevronRight size={16} aria-hidden="true" />
          </button>
        </div>
      </div>
    </section>
  );
}
