// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useState, useEffect } from "react";
import { motion } from "motion/react";
import { cn } from "~/lib/utils";

interface CountdownTimerProps {
  targetDate: Date;
  label?: string;
  variant?: "default" | "compact" | "inline";
  className?: string;
  onComplete?: () => void;
}

interface TimeLeft {
  days: number;
  hours: number;
  minutes: number;
  seconds: number;
}

// Initial value for SSR - will be updated client-side
const INITIAL_TIME: TimeLeft = { days: 0, hours: 0, minutes: 0, seconds: 0 };

function calculateTimeLeft(targetDate: Date): TimeLeft {
  const difference = targetDate.getTime() - new Date().getTime();

  if (difference <= 0) {
    return { days: 0, hours: 0, minutes: 0, seconds: 0 };
  }

  return {
    days: Math.floor(difference / (1000 * 60 * 60 * 24)),
    hours: Math.floor((difference / (1000 * 60 * 60)) % 24),
    minutes: Math.floor((difference / 1000 / 60) % 60),
    seconds: Math.floor((difference / 1000) % 60),
  };
}

function TimeUnit({
  value,
  label,
  variant,
}: {
  value: number;
  label: string;
  variant: "default" | "compact" | "inline";
}) {
  const formattedValue = value.toString().padStart(2, "0");

  if (variant === "inline") {
    return (
      <span className="font-mono font-bold">
        {formattedValue}
        <span className="text-muted-foreground text-xs ml-0.5">{label.charAt(0)}</span>
      </span>
    );
  }

  if (variant === "compact") {
    return (
      <div className="text-center">
        <motion.div
          key={value}
          initial={{ y: -10, opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          className="text-2xl md:text-3xl font-bold font-mono text-foreground"
        >
          {formattedValue}
        </motion.div>
        <div className="text-xs text-muted uppercase tracking-wide">{label}</div>
      </div>
    );
  }

  // Default variant
  return (
    <div className="flex flex-col items-center">
      <div className="relative">
        <div className="bg-surface-2 border border-border rounded-xl p-2 md:p-4 min-w-[58px] md:min-w-[90px]">
          <motion.div
            key={value}
            initial={{ y: -20, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            exit={{ y: 20, opacity: 0 }}
            className="text-2xl md:text-5xl font-bold font-mono text-foreground text-center"
          >
            {formattedValue}
          </motion.div>
        </div>
        {/* Glow effect */}
        <div className="absolute inset-0 bg-primary/10 rounded-xl blur-xl -z-10" />
      </div>
      <span className="mt-2 text-xs text-muted uppercase tracking-wider">{label}</span>
    </div>
  );
}

export function CountdownTimer({
  targetDate,
  label,
  variant = "default",
  className,
  onComplete,
}: CountdownTimerProps) {
  // Initialize with static value for SSR hydration compatibility
  const [timeLeft, setTimeLeft] = useState<TimeLeft>(INITIAL_TIME);
  const [isComplete, setIsComplete] = useState(false);

  // Calculate time only on client after mount
  useEffect(() => {
    // Immediately calculate on mount
    const initialTime = calculateTimeLeft(targetDate);
    setTimeLeft(initialTime);

    const timer = setInterval(() => {
      const newTimeLeft = calculateTimeLeft(targetDate);
      setTimeLeft(newTimeLeft);

      if (
        newTimeLeft.days === 0 &&
        newTimeLeft.hours === 0 &&
        newTimeLeft.minutes === 0 &&
        newTimeLeft.seconds === 0
      ) {
        setIsComplete(true);
        onComplete?.();
        clearInterval(timer);
      }
    }, 1000);

    return () => clearInterval(timer);
  }, [targetDate, onComplete]);

  if (isComplete) {
    return (
      <div className={cn("text-center", className)}>
        <span className="text-primary font-bold">Enrollment Closed!</span>
      </div>
    );
  }

  if (variant === "inline") {
    return (
      <div className={cn("inline-flex items-center gap-1", className)}>
        {label && <span className="text-muted mr-1">{label}</span>}
        <TimeUnit value={timeLeft.days} label="days" variant="inline" />
        <span className="text-muted">:</span>
        <TimeUnit value={timeLeft.hours} label="hours" variant="inline" />
        <span className="text-muted">:</span>
        <TimeUnit value={timeLeft.minutes} label="min" variant="inline" />
        <span className="text-muted">:</span>
        <TimeUnit value={timeLeft.seconds} label="sec" variant="inline" />
      </div>
    );
  }

  if (variant === "compact") {
    return (
      <div className={cn("flex items-center justify-center gap-4", className)}>
        {label && <span className="text-muted text-sm">{label}</span>}
        <div className="flex items-center gap-3">
          <TimeUnit value={timeLeft.days} label="Days" variant="compact" />
          <span className="text-2xl text-muted">:</span>
          <TimeUnit value={timeLeft.hours} label="Hours" variant="compact" />
          <span className="text-2xl text-muted">:</span>
          <TimeUnit value={timeLeft.minutes} label="Min" variant="compact" />
          <span className="text-2xl text-muted">:</span>
          <TimeUnit value={timeLeft.seconds} label="Sec" variant="compact" />
        </div>
      </div>
    );
  }

  // Default variant
  return (
    <div className={cn("text-center", className)}>
      {label && (
        <p className="text-muted mb-4 text-sm md:text-base">{label}</p>
      )}
      <div className="flex items-center justify-center gap-1.5 md:gap-4">
        <TimeUnit value={timeLeft.days} label="Days" variant="default" />
        <span className="text-xl md:text-5xl text-muted font-light">:</span>
        <TimeUnit value={timeLeft.hours} label="Hours" variant="default" />
        <span className="text-xl md:text-5xl text-muted font-light">:</span>
        <TimeUnit value={timeLeft.minutes} label="Minutes" variant="default" />
        <span className="text-xl md:text-5xl text-muted font-light">:</span>
        <TimeUnit value={timeLeft.seconds} label="Seconds" variant="default" />
      </div>
    </div>
  );
}
