"use client";

import { Container, Section } from "~/components/ui";
import { AnimatedCounter } from "~/components/animations";
import { ScrollReveal } from "~/components/animations";

interface StatsData {
  totalEnrolled: number;
  completionRate: number;
  companiesHiring: number;
  averageRating: number;
}

interface StatsSectionProps {
  stats?: StatsData;
}

export function StatsSection({ stats }: StatsSectionProps) {
  const displayStats = [
    { value: stats?.totalEnrolled ?? 500, suffix: "+", label: "Students Enrolled" },
    { value: stats?.completionRate ?? 95, suffix: "%", label: "Completion Rate" },
    { value: stats?.companiesHiring ?? 150, suffix: "+", label: "Companies Hiring" },
    { value: stats?.averageRating ?? 4.9, suffix: "/5", label: "Average Rating", decimals: 1 },
  ];

  return (
    <Section variant="muted" padding="md">
      <Container>
        <ScrollReveal>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-8">
            {displayStats.map((stat, index) => (
              <div key={index} className="text-center">
                <div className="text-4xl md:text-5xl font-bold text-primary mb-2">
                  <AnimatedCounter
                    value={stat.value}
                    suffix={stat.suffix}
                    duration={2.5}
                    decimals={stat.decimals ?? 0}
                  />
                </div>
                <p className="text-muted text-sm md:text-base">{stat.label}</p>
              </div>
            ))}
          </div>
        </ScrollReveal>
      </Container>
    </Section>
  );
}
