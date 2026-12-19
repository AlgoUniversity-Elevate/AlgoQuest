// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useState, useEffect } from "react";
import { motion } from "motion/react";
import { Play } from "lucide-react";
import { Button } from "~/components/ui";
import { cn } from "~/lib/utils";
import { AnalyticsEvent, track } from "~/lib/analytics";

// Deterministic pseudo-random based on seed for SSR compatibility
function seededRandom(seed: number) {
  const x = Math.sin(seed * 9999) * 10000;
  return x - Math.floor(x);
}

interface VideoHeroProps {
  videoUrl?: string;
  posterUrl?: string;
  headline: string;
  subheadline: string;
  ctaText: string;
  ctaHref: string;
  secondaryCtaText?: string;
  secondaryCtaHref?: string;
  stats?: { value: string; label: string }[];
  urgencyText?: string;
}

export function VideoHero({
  videoUrl = "https://www.youtube.com/embed/dQw4w9WgXcQ",
  posterUrl,
  headline,
  subheadline,
  ctaText,
  ctaHref,
  secondaryCtaText,
  secondaryCtaHref,
  stats,
  urgencyText,
}: VideoHeroProps) {
  const [showVideo, setShowVideo] = useState(false);
  const [isMounted, setIsMounted] = useState(false);

  const [displayedText, setDisplayedText] = useState(headline);
  const [showCursor, setShowCursor] = useState(false);

  useEffect(() => {
    setIsMounted(true);
  }, []);

  useEffect(() => {
    if (!isMounted) return;

    setDisplayedText("");
    setShowCursor(true);
    let index = 0;

    const timer = setInterval(() => {
      if (index <= headline.length) {
        setDisplayedText(headline.slice(0, index));
        index++;
      } else {
        clearInterval(timer);
        setTimeout(() => setShowCursor(false), 500);
      }
    }, 50);

    return () => clearInterval(timer);
  }, [headline, isMounted]);

  useEffect(() => {
    if (!isMounted || !showCursor) return;

    const cursorTimer = setInterval(() => {
      setShowCursor((prev) => !prev);
    }, 530);
    return () => clearInterval(cursorTimer);
  }, [isMounted, showCursor]);

  return (
    <section className="relative min-h-[100dvh] flex items-center justify-center overflow-hidden bg-black">
      {/* Background video */}
      <div className="absolute inset-0 overflow-hidden">
        <video
          autoPlay
          loop
          muted
          playsInline
          className="absolute inset-0 w-full h-full object-cover opacity-40"
        >
          <source
            src="https://d1lrk9cp1c3gxw.cloudfront.net/static/nurture/images/optimized/hero-video.mp4"
            type="video/mp4"
          />
        </video>
      </div>

      {/* Dark gradient overlay */}
      <div className="absolute inset-0 bg-gradient-to-b from-black/60 via-black/40 to-black" />

      {/* Radial glow */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[min(800px,100vw)] h-[min(600px,60vh)] bg-primary/5 rounded-full blur-3xl pointer-events-none" />

      {/* Noise overlay */}
      <div
        className="absolute inset-0 opacity-[0.02] pointer-events-none"
        style={{
          backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)'/%3E%3C/svg%3E")`,
        }}
      />

      {/* Floating particles — contained inside overflow-hidden wrapper */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        {[...Array(30)].map((_, i) => (
          <motion.div
            key={i}
            className="absolute rounded-full"
            style={{
              left: `${seededRandom(i * 3) * 100}%`,
              top: `${seededRandom(i * 3 + 1) * 100}%`,
              width: `${seededRandom(i * 5) * 3 + 2}px`,
              height: `${seededRandom(i * 5) * 3 + 2}px`,
              backgroundColor:
                i % 3 === 0 ? "rgba(239, 68, 68, 0.4)" : "rgba(255, 255, 255, 0.3)",
            }}
            animate={{
              y: [0, -150 - seededRandom(i * 4) * 100],
              opacity: [0, 0.8, 0],
              scale: [1, 1.2, 0.8],
            }}
            transition={{
              duration: seededRandom(i * 3 + 2) * 10 + 10,
              repeat: Infinity,
              delay: seededRandom(i * 7) * 8,
              ease: "easeInOut",
            }}
          />
        ))}
      </div>

      <div className="relative z-10 w-full max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-24 sm:py-20 text-center">
        {/* Urgency badge */}
        {urgencyText && (
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
            className="inline-flex items-center gap-2 bg-primary/20 border border-primary/30 rounded-full px-4 py-2 mb-6 sm:mb-8"
          >
            <span className="relative flex h-2 w-2 flex-shrink-0">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-primary opacity-75" />
              <span className="relative inline-flex rounded-full h-2 w-2 bg-primary" />
            </span>
            <span className="text-sm font-medium text-primary">{urgencyText}</span>
          </motion.div>
        )}

        {/* Main headline with typewriter effect */}
        <motion.h1
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="text-3xl sm:text-4xl md:text-5xl lg:text-7xl font-bold text-white mb-4 sm:mb-6 leading-tight break-words"
        >
          {displayedText}
          <span
            className={cn(
              "inline-block w-1 h-[0.85em] bg-primary ml-1 align-middle",
              showCursor ? "opacity-100" : "opacity-0"
            )}
          />
        </motion.h1>

        {/* Subheadline */}
        <motion.p
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.5 }}
          className="text-base sm:text-xl md:text-2xl text-white/70 w-full max-w-3xl mx-auto mb-6 sm:mb-8 px-2"
        >
          {subheadline}
        </motion.p>

        {/* Video player */}
        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.7 }}
          className="relative w-full max-w-4xl mx-auto mb-8 sm:mb-10"
        >
          {/* Glow effect behind video */}
          <div className="absolute -inset-1 bg-gradient-to-r from-primary/20 via-primary/10 to-primary/20 rounded-2xl blur-xl opacity-75" />

          {/* 16:9 container */}
          <div className="relative aspect-video w-full rounded-2xl overflow-hidden border border-white/10 shadow-2xl shadow-black/50">
            {!showVideo ? (
              <button
                type="button"
                aria-label="Play video"
                className="absolute inset-0 w-full h-full flex items-center justify-center cursor-pointer group focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                onClick={() => {
                  track(AnalyticsEvent.VIDEO_HERO_PLAYED, {});
                  setShowVideo(true);
                }}
              >
                {posterUrl ? (
                  <img
                    src={posterUrl}
                    alt="Video thumbnail"
                    className="absolute inset-0 w-full h-full object-cover"
                  />
                ) : (
                  <div className="absolute inset-0 bg-gradient-to-br from-surface-2 to-surface-3" />
                )}

                {/* Play button */}
                <motion.div
                  whileHover={{ scale: 1.1 }}
                  whileTap={{ scale: 0.95 }}
                  className="relative z-10 w-16 h-16 sm:w-20 sm:h-20 md:w-24 md:h-24 bg-primary rounded-full flex items-center justify-center shadow-lg shadow-primary/50 group-hover:shadow-primary/70 transition-shadow"
                >
                  <Play className="w-6 h-6 sm:w-8 sm:h-8 md:w-10 md:h-10 text-white ml-1" fill="white" />
                </motion.div>

                {/* Pulse ring */}
                <div className="absolute inset-0 flex items-center justify-center pointer-events-none" aria-hidden="true">
                  <div className="w-16 h-16 sm:w-20 sm:h-20 md:w-24 md:h-24 rounded-full bg-primary/30 animate-ping" />
                </div>
              </button>
            ) : (
              <iframe
                src={`${videoUrl}?autoplay=1&rel=0`}
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
                allowFullScreen
                className="absolute inset-0 w-full h-full border-0"
                title="Course overview video"
              />
            )}
          </div>
        </motion.div>

        {/* CTA Buttons */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.9 }}
          className="mb-10 sm:mb-12 flex flex-col sm:flex-row items-center justify-center gap-4"
        >
          <a href={ctaHref} onClick={() => track(AnalyticsEvent.CTA_CLICKED, { cta: "primary", location: "hero", label: ctaText })}>
            <Button
              size="lg"
              glow
              className="text-base sm:text-lg px-6 sm:px-10 py-4 sm:py-6 relative overflow-hidden group"
            >
              <span className="relative z-10">{ctaText}</span>
              <div className="absolute inset-0 -translate-x-full group-hover:translate-x-full transition-transform duration-700 bg-gradient-to-r from-transparent via-white/20 to-transparent" />
            </Button>
          </a>
          {secondaryCtaText && secondaryCtaHref && (
            <a href={secondaryCtaHref} onClick={() => track(AnalyticsEvent.CTA_CLICKED, { cta: "secondary", location: "hero", label: secondaryCtaText })}>
              <Button
                size="lg"
                variant="secondary"
                className="text-base sm:text-lg px-6 sm:px-10 py-4 sm:py-6"
              >
                {secondaryCtaText}
              </Button>
            </a>
          )}
        </motion.div>

        {/* Stats row */}
        {stats && stats.length > 0 && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 1.1 }}
            className="flex flex-wrap justify-center gap-6 sm:gap-8 md:gap-16"
          >
            {stats.map((stat, index) => (
              <motion.div
                key={index}
                initial={{ opacity: 0, scale: 0.8 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: 1.2 + index * 0.1 }}
                className="text-center min-w-[70px]"
              >
                <div className="text-xl sm:text-2xl md:text-4xl font-bold text-white mb-1">
                  {stat.value}
                </div>
                <div className="text-xs sm:text-sm text-white/60">{stat.label}</div>
              </motion.div>
            ))}
          </motion.div>
        )}
      </div>

      {/* Scroll indicator */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 1.5 }}
        className="absolute bottom-6 sm:bottom-8 left-1/2 -translate-x-1/2"
      >
        <motion.div
          animate={{ y: [0, 8, 0] }}
          transition={{ duration: 1.5, repeat: Infinity }}
          className="w-6 h-10 border-2 border-white/30 rounded-full flex justify-center pt-2"
        >
          <div className="w-1.5 h-3 bg-white/50 rounded-full" />
        </motion.div>
      </motion.div>
    </section>
  );
}
