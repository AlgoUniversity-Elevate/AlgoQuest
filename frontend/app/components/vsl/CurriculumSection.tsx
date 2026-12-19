// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useState, useRef } from "react";
import { motion, AnimatePresence, useInView } from "motion/react";
import { ChevronDown, Clock, Code, BookOpen, Zap, CheckCircle } from "lucide-react";
import { cn } from "~/lib/utils";
import { Badge } from "~/components/ui";

interface Module {
  week: string;
  title: string;
  description: string;
  topics: string[];
  project?: string;
  duration?: string;
}

interface CurriculumSectionProps {
  modules: Module[];
  title?: string;
  subtitle?: string;
}

export function CurriculumSection({
  modules,
  title = "What You'll Learn",
  subtitle = "A comprehensive, project-based curriculum designed by industry experts",
}: CurriculumSectionProps) {
  const [expandedIndex, setExpandedIndex] = useState<number | null>(0);
  const ref = useRef<HTMLDivElement>(null);
  const isInView = useInView(ref, { once: true, margin: "-100px" });

  return (
    <section ref={ref} className="py-20 bg-background">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={isInView ? { opacity: 1, y: 0 } : {}}
          transition={{ duration: 0.5 }}
          className="text-center mb-12"
        >
          <Badge variant="primary" size="md" className="mb-4">
            Curriculum
          </Badge>
          <h2 className="text-3xl md:text-4xl font-bold mb-4 text-foreground">
            {title}
          </h2>
          <p className="text-muted max-w-2xl mx-auto">{subtitle}</p>
        </motion.div>

        {/* Timeline */}
        <div className="relative">
          {/* Vertical line */}
          <div className="absolute left-4 md:left-8 top-0 bottom-0 w-0.5 bg-gradient-to-b from-primary via-primary/50 to-transparent" />

          {/* Modules */}
          <div className="space-y-4">
            {modules.map((module, index) => (
              <motion.div
                key={index}
                initial={{ opacity: 0, x: -20 }}
                animate={isInView ? { opacity: 1, x: 0 } : {}}
                transition={{ duration: 0.5, delay: index * 0.1 }}
              >
                <ModuleCard
                  module={module}
                  index={index}
                  isExpanded={expandedIndex === index}
                  onToggle={() =>
                    setExpandedIndex(expandedIndex === index ? null : index)
                  }
                />
              </motion.div>
            ))}
          </div>
        </div>

        {/* Summary */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={isInView ? { opacity: 1, y: 0 } : {}}
          transition={{ duration: 0.5, delay: 0.5 }}
          className="mt-12 grid grid-cols-2 md:grid-cols-4 gap-4"
        >
          {[
            { icon: <Clock className="w-5 h-5" />, value: "12 Weeks", label: "Duration" },
            { icon: <Code className="w-5 h-5" />, value: "6+", label: "Projects" },
            { icon: <BookOpen className="w-5 h-5" />, value: "100+", label: "Hours" },
            { icon: <Zap className="w-5 h-5" />, value: "Lifetime", label: "Access" },
          ].map((stat, index) => (
            <div
              key={index}
              className="text-center p-4 bg-surface-1 rounded-xl border border-border"
            >
              <div className="inline-flex items-center justify-center w-10 h-10 bg-primary/20 rounded-full text-primary mb-2">
                {stat.icon}
              </div>
              <p className="text-xl font-bold text-foreground">{stat.value}</p>
              <p className="text-sm text-muted">{stat.label}</p>
            </div>
          ))}
        </motion.div>
      </div>
    </section>
  );
}

function ModuleCard({
  module,
  index,
  isExpanded,
  onToggle,
}: {
  module: Module;
  index: number;
  isExpanded: boolean;
  onToggle: () => void;
}) {
  return (
    <div className="relative pl-12 md:pl-20">
      {/* Timeline dot */}
      <div
        className={cn(
          "absolute left-2 md:left-6 w-5 h-5 rounded-full border-2 transition-colors",
          isExpanded
            ? "bg-primary border-primary"
            : "bg-surface-1 border-primary/50"
        )}
      >
        {isExpanded && (
          <motion.div
            layoutId="active-dot"
            className="absolute inset-0 rounded-full bg-primary animate-ping"
          />
        )}
      </div>

      <div
        className={cn(
          "bg-card border rounded-2xl overflow-hidden transition-all",
          isExpanded ? "border-primary shadow-lg shadow-primary/10" : "border-border hover:border-primary/50"
        )}
      >
        {/* Header */}
        <button
          type="button"
          onClick={onToggle}
          aria-expanded={isExpanded}
          className="w-full p-4 md:p-6 flex items-center justify-between text-left cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-inset rounded-2xl"
        >
          <div className="flex items-center gap-4">
            <Badge variant="default" size="sm" className="font-mono">
              {module.week}
            </Badge>
            <div>
              <h3 className="font-semibold text-foreground">{module.title}</h3>
              {module.duration && (
                <p className="text-sm text-muted flex items-center gap-1 mt-1">
                  <Clock className="w-3 h-3" aria-hidden="true" />
                  {module.duration}
                </p>
              )}
            </div>
          </div>
          <motion.div
            animate={{ rotate: isExpanded ? 180 : 0 }}
            transition={{ duration: 0.2 }}
          >
            <ChevronDown className="w-5 h-5 text-muted" aria-hidden="true" />
          </motion.div>
        </button>

        {/* Expanded content */}
        <AnimatePresence>
          {isExpanded && (
            <motion.div
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: "auto", opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.3 }}
            >
              <div className="px-4 md:px-6 pb-6 border-t border-border pt-4">
                <p className="text-muted mb-4">{module.description}</p>

                {/* Topics */}
                <div className="space-y-2 mb-4">
                  <p className="text-sm font-medium text-foreground">Topics covered:</p>
                  <div className="grid md:grid-cols-2 gap-2">
                    {module.topics.map((topic, i) => (
                      <div
                        key={i}
                        className="flex items-center gap-2 text-sm text-muted"
                      >
                        <CheckCircle className="w-4 h-4 text-success flex-shrink-0" />
                        {topic}
                      </div>
                    ))}
                  </div>
                </div>

                {/* Project */}
                {module.project && (
                  <div className="bg-primary/10 border border-primary/20 rounded-xl p-4">
                    <div className="flex items-center gap-2 text-primary mb-1">
                      <Code className="w-4 h-4" />
                      <span className="text-sm font-medium">Hands-on Project</span>
                    </div>
                    <p className="text-foreground">{module.project}</p>
                  </div>
                )}
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
