"use client";

import { useState, useEffect } from "react";
import { motion } from "motion/react";
import { LogIn } from "lucide-react";
import { Link } from "react-router";
import { Button, Container } from "~/components/ui";
import { CountdownTimer } from "./CountdownTimer";
import { useAuth } from "~/lib/auth";
import { UserMenu } from "~/components/auth";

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

  useEffect(() => {
    if (alwaysVisible) return;

    const handleScroll = () => {
      setScrollVisible(window.scrollY > showAfterScroll);
    };

    window.addEventListener("scroll", handleScroll, { passive: true });
    return () => window.removeEventListener("scroll", handleScroll);
  }, [showAfterScroll, alwaysVisible]);

  const isVisible = alwaysVisible || scrollVisible;

  if (!isVisible) return null;

  return (
    <motion.header
      key="sticky-header"
      initial={{ y: -100, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: 0.3 }}
      className="fixed top-0 left-0 right-0 z-50 bg-surface-1/80 backdrop-blur-lg border-b border-border"
    >
      <Container>
        <div className="flex items-center justify-between h-20">
          {/* Logo */}
          <div className="flex items-center gap-4">
            <Link to="/">
              {logo || (
                <img src="/AlgoU_yc_white.png" alt="AlgoUniversity" className="h-14" />
              )}
            </Link>
          </div>

          {/* Center - Countdown or urgency */}
          <div className="hidden md:flex items-center gap-4">
            {urgencyText && (
              <div className="flex items-center gap-2 text-sm">
                <span className="relative flex h-2 w-2">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-primary opacity-75"></span>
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
          <div className="flex items-center gap-3">
            {!isLoading && (
              isAuthenticated ? (
                <UserMenu />
              ) : (
                <Link to="/signin">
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
