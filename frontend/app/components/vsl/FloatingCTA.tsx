// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "motion/react";
import { ArrowRight, X } from "lucide-react";
import { Button } from "~/components/ui";
import { AnalyticsEvent, track } from "~/lib/analytics";

interface FloatingCTAProps {
  ctaText: string;
  ctaHref: string;
  price?: string;
  originalPrice?: string;
  showAfterScroll?: number;
  dismissible?: boolean;
}

export function FloatingCTA({
  ctaText,
  ctaHref,
  price,
  originalPrice,
  showAfterScroll = 800,
  dismissible = true,
}: FloatingCTAProps) {
  const [isVisible, setIsVisible] = useState(false);
  const [isDismissed, setIsDismissed] = useState(false);

  useEffect(() => {
    const handleScroll = () => {
      if (window.scrollY > showAfterScroll && !isDismissed) {
        setIsVisible(true);
      } else if (window.scrollY <= showAfterScroll) {
        setIsVisible(false);
      }
    };

    window.addEventListener("scroll", handleScroll, { passive: true });
    return () => window.removeEventListener("scroll", handleScroll);
  }, [showAfterScroll, isDismissed]);

  const handleDismiss = () => {
    setIsDismissed(true);
    setIsVisible(false);
  };

  return (
    <AnimatePresence>
      {isVisible && (
        <motion.div
          initial={{ y: 100, opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          exit={{ y: 100, opacity: 0 }}
          transition={{ duration: 0.3 }}
          className="fixed bottom-0 left-0 right-0 z-50 md:hidden"
        >
          <div className="bg-surface-1/95 backdrop-blur-lg border-t border-border p-4">
            <div className="flex items-center justify-between gap-4">
              {/* Price info */}
              {price && (
                <div className="flex flex-col">
                  <div className="flex items-center gap-2">
                    <span className="text-lg font-bold text-foreground">{price}</span>
                    {originalPrice && (
                      <span className="text-sm text-muted line-through">{originalPrice}</span>
                    )}
                  </div>
                  <span className="text-xs text-muted">Limited time offer</span>
                </div>
              )}

              {/* CTA Button */}
              <a href={ctaHref} className="flex-1 max-w-[200px]" onClick={() => track(AnalyticsEvent.CTA_CLICKED, { cta: "enroll", location: "floating_cta_mobile", label: ctaText })}>
                <Button className="w-full gap-1.5" size="sm">
                  {ctaText}
                  <ArrowRight className="w-4 h-4" />
                </Button>
              </a>

              {/* Dismiss button */}
              {dismissible && (
                <button
                  onClick={handleDismiss}
                  className="p-2 text-muted hover:text-foreground transition-colors"
                >
                  <X className="w-5 h-5" />
                </button>
              )}
            </div>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

// Desktop version - bottom right corner
export function FloatingCTADesktop({
  ctaText,
  ctaHref,
  showAfterScroll = 1200,
  hideAtFooter = true,
}: {
  ctaText: string;
  ctaHref: string;
  showAfterScroll?: number;
  hideAtFooter?: boolean;
}) {
  const [isVisible, setIsVisible] = useState(false);

  useEffect(() => {
    const handleScroll = () => {
      const scrollY = window.scrollY;
      const windowHeight = window.innerHeight;
      const documentHeight = document.documentElement.scrollHeight;

      // Hide when near footer (within 300px of bottom)
      const nearFooter = hideAtFooter && (scrollY + windowHeight > documentHeight - 300);

      setIsVisible(scrollY > showAfterScroll && !nearFooter);
    };

    window.addEventListener("scroll", handleScroll, { passive: true });
    return () => window.removeEventListener("scroll", handleScroll);
  }, [showAfterScroll, hideAtFooter]);

  return (
    <AnimatePresence>
      {isVisible && (
        <motion.div
          initial={{ x: 100, opacity: 0 }}
          animate={{ x: 0, opacity: 1 }}
          exit={{ x: 100, opacity: 0 }}
          transition={{ duration: 0.3 }}
          className="fixed bottom-8 right-8 z-50 hidden md:block"
        >
          <div className="bg-surface-2 border border-border rounded-2xl p-4 shadow-2xl">
            <div className="flex items-center gap-2 text-sm mb-3">
              <span className="relative flex h-2 w-2">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-primary opacity-75"></span>
                <span className="relative inline-flex rounded-full h-2 w-2 bg-primary"></span>
              </span>
              <span className="text-muted">
                Only <span className="text-primary font-semibold">a few</span> seats left
              </span>
            </div>
            <a href={ctaHref} onClick={() => track(AnalyticsEvent.CTA_CLICKED, { cta: "enroll", location: "floating_cta_desktop", label: ctaText })}>
              <Button glow className="w-full gap-1.5">
                {ctaText}
                <ArrowRight className="w-4 h-4" />
              </Button>
            </a>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
