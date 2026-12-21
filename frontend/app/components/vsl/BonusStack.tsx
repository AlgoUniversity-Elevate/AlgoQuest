// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useRef } from "react";
import { motion, useInView } from "motion/react";
import { Gift, Sparkles, Check } from "lucide-react";
import { Badge } from "~/components/ui";

interface Bonus {
  title: string;
  description: string;
  value: string;
  icon: React.ReactNode;
  features?: string[];
}

interface BonusStackProps {
  bonuses: Bonus[];
  title?: string;
  subtitle?: string;
  totalValue?: string;
}

export function BonusStack({
  bonuses,
  title = "Exclusive Bonuses",
  subtitle = "Get instant access to these bonuses when you enroll today",
  totalValue,
}: BonusStackProps) {
  const ref = useRef<HTMLDivElement>(null);
  const isInView = useInView(ref, { once: true, margin: "-100px" });

  const calculatedTotal = totalValue ||
    `₹${bonuses.reduce((sum, b) => sum + parseInt(b.value.replace(/[^0-9]/g, '')), 0).toLocaleString()}`;

  return (
    <section ref={ref} className="py-20 bg-background relative overflow-hidden">
      {/* Background decoration */}
      <div className="absolute inset-0 pointer-events-none">
        <div className="absolute top-1/4 -left-48 w-96 h-96 bg-primary/5 rounded-full blur-3xl" />
        <div className="absolute bottom-1/4 -right-48 w-96 h-96 bg-primary/5 rounded-full blur-3xl" />
      </div>

      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 relative">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={isInView ? { opacity: 1, y: 0 } : {}}
          transition={{ duration: 0.5 }}
          className="text-center mb-12"
        >
          <div className="inline-flex items-center gap-2 bg-yellow-500/20 border border-yellow-500/30 rounded-full px-4 py-2 mb-4">
            <Gift className="w-4 h-4 text-yellow-500" />
            <span className="text-sm font-medium text-yellow-500">
              Bonuses Worth {calculatedTotal}
            </span>
          </div>
          <h2 className="text-3xl md:text-4xl font-bold mb-4 text-foreground">
            {title}
          </h2>
          <p className="text-muted max-w-2xl mx-auto">{subtitle}</p>
        </motion.div>

        {/* Bonus Cards */}
        <div className="space-y-4">
          {bonuses.map((bonus, index) => (
            <motion.div
              key={index}
              initial={{ opacity: 0, x: index % 2 === 0 ? -30 : 30 }}
              animate={isInView ? { opacity: 1, x: 0 } : {}}
              transition={{ duration: 0.5, delay: index * 0.1 }}
            >
              <BonusCard bonus={bonus} index={index + 1} />
            </motion.div>
          ))}
        </div>

        {/* Total Value */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={isInView ? { opacity: 1, y: 0 } : {}}
          transition={{ duration: 0.5, delay: 0.5 }}
          className="mt-12 text-center"
        >
          <div className="inline-block bg-gradient-to-r from-primary/20 via-primary/10 to-primary/20 border border-primary/30 rounded-2xl p-6">
            <p className="text-sm text-muted mb-2">Total Bonus Value</p>
            <p className="text-4xl font-bold text-primary">{calculatedTotal}</p>
            <p className="text-sm text-success mt-2 flex items-center justify-center gap-1">
              <Sparkles className="w-4 h-4" />
              Included FREE with your enrollment
            </p>
          </div>
        </motion.div>
      </div>
    </section>
  );
}

function BonusCard({ bonus, index }: { bonus: Bonus; index: number }) {
  return (
    <div className="bg-card border border-border rounded-2xl p-5 sm:p-6 hover:border-primary/50 transition-colors group">
      <div className="flex items-start gap-3 sm:gap-4">
        {/* Icon */}
        <div className="w-10 h-10 sm:w-12 sm:h-12 bg-primary/20 rounded-xl flex items-center justify-center text-primary flex-shrink-0 group-hover:bg-primary group-hover:text-white transition-colors">
          {bonus.icon}
        </div>

        {/* Content */}
        <div className="flex-1 min-w-0">
          <div className="flex items-start justify-between gap-3 mb-2 flex-wrap">
            <div className="flex-1 min-w-0">
              <Badge variant="default" size="sm" className="mb-2">
                Bonus #{index}
              </Badge>
              <h3 className="text-base sm:text-lg font-semibold text-foreground">
                {bonus.title}
              </h3>
            </div>
            <div className="text-right flex-shrink-0">
              <p className="text-xs text-muted">Value</p>
              <p className="text-lg sm:text-xl font-bold text-primary">{bonus.value}</p>
            </div>
          </div>

          <p className="text-muted text-sm mb-3">{bonus.description}</p>

          {/* Features */}
          {bonus.features && bonus.features.length > 0 && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5 sm:gap-2">
              {bonus.features.map((feature, i) => (
                <div
                  key={i}
                  className="flex items-center gap-2 text-sm text-muted"
                >
                  <Check className="w-3 h-3 text-success flex-shrink-0" />
                  {feature}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
