// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "motion/react";
import { ChevronLeft, ChevronRight, Quote } from "lucide-react";
import { Container, Section } from "~/components/ui";
import { ScrollReveal } from "~/components/animations";
import { cn } from "~/lib/utils";

interface Testimonial {
  id: number;
  name: string;
  role: string;
  company: string;
  image: string;
  content: string;
}

const testimonials: Testimonial[] = [
  {
    id: 1,
    name: "Sample Learner A",
    role: "Software Engineer",
    company: "Example Co.",
    image: "https://api.dicebear.com/7.x/avataaars/svg?seed=a",
    content: "Sample testimonial. Replace this placeholder text with feedback from your own learners.",
  },
  {
    id: 2,
    name: "Sample Learner B",
    role: "Data Engineer",
    company: "Example Co.",
    image: "https://api.dicebear.com/7.x/avataaars/svg?seed=b",
    content: "Sample testimonial. This is placeholder content and not a real learner's review.",
  },
];

export function TestimonialsSection() {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [direction, setDirection] = useState(0);
  const [paused, setPaused] = useState(false);

  useEffect(() => {
    if (paused) return;
    if (typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return;
    const timer = setInterval(() => {
      setDirection(1);
      setCurrentIndex((prev) => (prev + 1) % testimonials.length);
    }, 5000);

    return () => clearInterval(timer);
  }, [paused]);

  const handlePrev = () => {
    setPaused(true);
    setDirection(-1);
    setCurrentIndex((prev) => (prev - 1 + testimonials.length) % testimonials.length);
  };

  const handleNext = () => {
    setPaused(true);
    setDirection(1);
    setCurrentIndex((prev) => (prev + 1) % testimonials.length);
  };

  const variants = {
    enter: (direction: number) => ({
      x: direction > 0 ? 300 : -300,
      opacity: 0,
    }),
    center: {
      x: 0,
      opacity: 1,
    },
    exit: (direction: number) => ({
      x: direction < 0 ? 300 : -300,
      opacity: 0,
    }),
  };

  return (
    <Section variant="default" padding="lg">
      <Container size="md">
        <ScrollReveal>
          <div className="text-center mb-12">
            <h2 className="text-3xl md:text-4xl font-bold mb-4">
              What Our Students Say
            </h2>
            <p className="text-muted max-w-2xl mx-auto">
              Hear from professionals who transformed their careers through our cohort programs.
            </p>
          </div>
        </ScrollReveal>

        <div
          className="relative"
          role="region"
          aria-roledescription="carousel"
          aria-label="Student testimonials"
          onMouseEnter={() => setPaused(true)}
          onMouseLeave={() => setPaused(false)}
          onFocus={() => setPaused(true)}
          onBlur={() => setPaused(false)}
        >
          <div className="overflow-hidden" aria-live={paused ? "polite" : "off"} aria-atomic="true">
            <AnimatePresence initial={false} custom={direction} mode="wait">
              <motion.div
                key={currentIndex}
                custom={direction}
                variants={variants}
                initial="enter"
                animate="center"
                exit="exit"
                transition={{ duration: 0.3, ease: "easeInOut" }}
                className="bg-surface-1 rounded-2xl p-8 md:p-12"
              >
                <Quote className="w-12 h-12 text-primary/30 mb-6" />
                <p className="text-lg md:text-xl text-foreground mb-8 leading-relaxed">
                  "{testimonials[currentIndex].content}"
                </p>
                <div className="flex items-center gap-4">
                  <img
                    src={testimonials[currentIndex].image}
                    alt={testimonials[currentIndex].name}
                    className="w-14 h-14 rounded-full bg-surface-2"
                  />
                  <div>
                    <h4 className="font-semibold text-foreground">
                      {testimonials[currentIndex].name}
                    </h4>
                    <p className="text-muted text-sm">
                      {testimonials[currentIndex].role} at {testimonials[currentIndex].company}
                    </p>
                  </div>
                </div>
              </motion.div>
            </AnimatePresence>
          </div>

          {/* Navigation */}
          <div className="flex items-center justify-center gap-4 mt-8">
            <button
              type="button"
              onClick={handlePrev}
              onKeyDown={(e) => {
                if (e.key === "ArrowLeft") handlePrev();
                if (e.key === "ArrowRight") handleNext();
              }}
              aria-label="Previous testimonial"
              className="w-10 h-10 rounded-full bg-surface-2 hover:bg-surface-3 flex items-center justify-center transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
            >
              <ChevronLeft className="w-5 h-5" aria-hidden="true" />
            </button>

            <div className="flex gap-2">
              {testimonials.map((_, index) => (
                <button
                  type="button"
                  key={index}
                  aria-label={`Go to testimonial ${index + 1}`}
                  aria-current={index === currentIndex ? "true" : undefined}
                  onClick={() => {
                    setPaused(true);
                    setDirection(index > currentIndex ? 1 : -1);
                    setCurrentIndex(index);
                  }}
                  onKeyDown={(e) => {
                    if (e.key === "ArrowLeft") handlePrev();
                    if (e.key === "ArrowRight") handleNext();
                  }}
                  className={cn(
                    "w-2 h-2 rounded-full transition-all duration-300 focus:outline-none focus-visible:ring-2 focus-visible:ring-primary",
                    index === currentIndex
                      ? "w-6 bg-primary"
                      : "bg-surface-3 hover:bg-muted"
                  )}
                />
              ))}
            </div>

            <button
              type="button"
              onClick={handleNext}
              onKeyDown={(e) => {
                if (e.key === "ArrowLeft") handlePrev();
                if (e.key === "ArrowRight") handleNext();
              }}
              aria-label="Next testimonial"
              className="w-10 h-10 rounded-full bg-surface-2 hover:bg-surface-3 flex items-center justify-center transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
            >
              <ChevronRight className="w-5 h-5" aria-hidden="true" />
            </button>
          </div>
        </div>
      </Container>
    </Section>
  );
}
