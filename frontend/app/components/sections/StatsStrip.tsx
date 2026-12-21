// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { AnimatedCounter } from "~/components/animations";
import { ScrollReveal } from "~/components/animations";

interface StatsData {
  totalEnrolled?: number;
  completionRate?: number;
  companiesHiring?: number;
  averageRating?: number;
}

interface StatsStripProps {
  stats?: StatsData | null;
}

export function StatsStrip({}: StatsStripProps) {
  const items = [
    {
      value: 1000,
      suffix: "+",
      label: "Students Enrolled",
    },
    {
      value: 90,
      suffix: "%",
      label: "Completion Rate",
    },
    {
      value: 10,
      suffix: "+",
      label: "Companies Hiring",
    },
    {
      value: 4.5,
      suffix: "/5",
      label: "Learner Rating",
      decimals: 1,
    },
  ];

  return (
    <section
      className="bg-surface-1 border-t border-b border-border"
      aria-label="Platform statistics"
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <ScrollReveal>
          <div className="grid grid-cols-2 md:grid-cols-4">
            {items.map((item, index) => (
              <div
                key={item.label}
                className={`py-8 sm:py-10 px-4 sm:px-8 text-center ${
                  index < items.length - 1
                    ? "border-b md:border-b-0 md:border-r border-border"
                    : ""
                } ${index % 2 === 0 && index < items.length - 1 ? "border-r md:border-r-0" : ""}`}
              >
                <div className="text-3xl sm:text-4xl md:text-5xl font-bold text-primary mb-1 tabular-nums">
                  <AnimatedCounter
                    value={item.value}
                    suffix={item.suffix}
                    duration={2.2}
                    decimals={item.decimals ?? 0}
                  />
                </div>
                <p className="text-[10px] sm:text-xs uppercase tracking-[0.12em] text-muted font-medium mt-1">
                  {item.label}
                </p>
              </div>
            ))}
          </div>
        </ScrollReveal>
      </div>
    </section>
  );
}
