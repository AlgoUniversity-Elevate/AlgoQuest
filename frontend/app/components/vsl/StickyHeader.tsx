// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useState, useEffect } from "react";
import { motion } from "motion/react";
import { LogIn, Sun, Moon } from "lucide-react";
import { Link } from "react-router";
import { Button, Container } from "~/components/ui";
import { CountdownTimer } from "./CountdownTimer";
import { useAuth } from "~/lib/auth";
import { UserMenu } from "~/components/auth";
import { useTheme } from "~/lib/theme";
import { GlobalSearch } from "../GlobalSearch";
import { AnalyticsEvent, track } from "~/lib/analytics";
import { BrandLogo } from "~/components/ui/BrandLogo";

interface StickyHeaderProps {
  logo?: React.ReactNode;
  alwaysVisible?: boolean;
  showAfterScroll?: number;
  countdownDate?: Date;
  urgencyText?: string;
}

export function StickyHeader({
  logo,
  alwaysVisible = false,
  showAfterScroll = 600,
  countdownDate,
  urgencyText = "Limited Seats",
}: StickyHeaderProps) {
  const [scrollVisible, setScrollVisible] = useState(false);
  const { isAuthenticated, isLoading } = useAuth();
  const { colorMode, toggleColorMode } = useTheme();

  useEffect(() => {
    if (alwaysVisible) return;

    const handleScroll = () => {
      setScrollVisible(window.scrollY > showAfterScroll);
    };

    window.addEventListener("scroll", handleScroll, { passive: true });
    return () => window.removeEventListener("scroll", handleScroll);
  }, [showAfterScroll, alwaysVisible]);

  const isVisible = alwaysVisible || scrollVisible;
  const isDark = colorMode === "dark";

  if (!isVisible) return null;

  return (
    <motion.header
      key="sticky-header"
      initial={{ y: -100, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: 0.3 }}
      className={`fixed top-0 left-0 right-0 z-50 backdrop-blur-lg border-b ${
        isDark
          ? "bg-zinc-900/90 border-zinc-800"
          : "bg-white/90 border-zinc-200"
      }`}
    >
      <Container>
        <div className="flex items-center justify-between h-16">
          {/* Logo */}
          <div className="flex items-center gap-4">
            <Link
              to="/"
              aria-label="AlgoUniversity home"
              className="rounded focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
            >
              {logo || (
                <BrandLogo size="nav" surface={isDark ? "dark" : "auto"} />
              )}
            </Link>
          </div>

          {/* Center - Countdown or urgency */}
          <div className="hidden md:flex items-center gap-4">
            {urgencyText && (
              <div className="flex items-center gap-2 text-sm">
                <span className="relative flex h-2 w-2" aria-hidden="true">
                  <span className="animate-ping motion-reduce:animate-none absolute inline-flex h-full w-full rounded-full bg-primary opacity-75"></span>
                  <span className="relative inline-flex rounded-full h-2 w-2 bg-primary"></span>
                </span>
                <span className="text-primary font-medium">{urgencyText}</span>
              </div>
            )}
            {countdownDate && (
              <CountdownTimer
                targetDate={countdownDate}
                variant="inline"
                className="text-sm"
              />
            )}
          </div>

          {/* Auth */}
          <div className={`${isDark ? "force-dark" : ""} flex items-center gap-3`}>
            {isAuthenticated && <GlobalSearch />}
            <button
              type="button"
              onClick={toggleColorMode}
              aria-label="Toggle color mode"
              className="w-8 h-8 flex items-center justify-center rounded-lg text-muted hover:text-foreground hover:bg-surface-2 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
            >
              {colorMode === "dark" ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>
            {!isLoading && (
              isAuthenticated ? (
                <UserMenu />
              ) : (
                <Link to="/signin" onClick={() => track(AnalyticsEvent.CTA_CLICKED, { cta: "sign_in", location: "sticky_header" })}>
                  <Button variant="ghost" size="sm" className="gap-1.5">
                    <LogIn className="w-4 h-4" />
                    <span className="hidden sm:inline">Sign In</span>
                  </Button>
                </Link>
              )
            )}
          </div>
        </div>
      </Container>
    </motion.header>
  );
}
