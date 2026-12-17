// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useEffect, useCallback, useState } from "react";
import { Link, useNavigate } from "react-router";
import { motion, AnimatePresence } from "framer-motion";
import { Layers, LayoutDashboard, User, LogOut, ChevronDown, Loader2 } from "lucide-react";
import { Button } from "~/components/ui";
import { useAuth } from "~/lib/auth";
import { api, type ProfileData } from "~/lib/api";
import { SubmitModal } from "~/components/showcase/SubmitModal";
import { StickyHeader } from "~/components/vsl";
import { AnalyticsEvent, track } from "~/lib/analytics";
import { Overview, Skeleton } from "~/components/profile/ProfileOverview";
import { ConfettiCanvas } from "~/components/profile/BadgesSection";
import { Settings } from "~/components/profile/ProfileSettings";

export function getInitials(name: string) {
  return name
    .split(" ")
    .map((n) => n[0])
    .join("")
    .substring(0, 2)
    .toUpperCase();
}

function relativeTime(iso: string): string {
  const diff = Date.now() - new Date(iso).getTime();
  const days = Math.floor(diff / 86400000);
  if (days === 0) return "today";
  if (days === 1) return "yesterday";
  if (days < 7) return `${days} days ago`;
  if (days < 30) return `${Math.floor(days / 7)} weeks ago`;
  if (days < 365) return `${Math.floor(days / 30)} months ago`;
  return `${Math.floor(days / 365)} years ago`;
}

// ── Confetti Canvas ───────────────────────────────────────────────────────────

export function meta() {
  return [
    { title: "Profile — AlgoUniversity" },
    { name: "description", content: "Your learning profile and progress." },
  ];
}

// ── Seen badges key ───────────────────────────────────────────────────────────
const SEEN_BADGES_KEY = "algoquest_seen_badges";

// ── Main export ───────────────────────────────────────────────────────────────
export default function Profile() {
  const { isAuthenticated, isLoading: authLoading } = useAuth();
  const navigate = useNavigate();
  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"overview" | "settings">(
    "overview",
  );
  const [runConfetti, setRunConfetti] = useState(false);

  useEffect(() => {
    if (!authLoading && !isAuthenticated) navigate("/signin?redirect=/profile");
  }, [authLoading, isAuthenticated, navigate]);

  const checkAndFireConfetti = useCallback((data: ProfileData) => {
    const unlockedIds = data.badges.filter((b) => b.unlocked).map((b) => b.id);
    if (unlockedIds.length === 0) return;
    const raw = localStorage.getItem(SEEN_BADGES_KEY) ?? "";
    const seen = new Set(raw ? raw.split(",") : []);
    const hasNew = unlockedIds.some((id) => !seen.has(id));
    if (hasNew) {
      setRunConfetti(true);
      localStorage.setItem(SEEN_BADGES_KEY, unlockedIds.join(","));
      setTimeout(() => setRunConfetti(false), 5000);
    }
  }, []);

  useEffect(() => {
    if (!isAuthenticated) return;
    api
      .fetchProfile()
      .then((data) => {
        setProfile(data);
        checkAndFireConfetti(data);
      })
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Failed to load profile"),
      )
      .finally(() => setIsLoading(false));
  }, [isAuthenticated, checkAndFireConfetti]);

  if (authLoading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  if (!isAuthenticated) return null;

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <ConfettiCanvas run={runConfetti} />
      <StickyHeader alwaysVisible urgencyText="" />

      <main className="flex-1 mt-20 p-6 md:p-8 max-w-7xl mx-auto w-full">
        {/* Header row: title + tab switcher */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8">
          <h1 className="text-2xl font-bold text-foreground">Your Profile</h1>
          <div className="flex gap-1 bg-surface-1 border border-border rounded-lg p-1 w-fit">
            {(["overview", "settings"] as const).map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={`px-5 py-1.5 rounded-md text-sm font-medium capitalize transition-all ${
                  activeTab === tab
                    ? "bg-surface-3 text-foreground shadow-sm"
                    : "text-muted hover:text-foreground"
                }`}
              >
                {tab.charAt(0).toUpperCase() + tab.slice(1)}
              </button>
            ))}
          </div>
        </div>

        {/* Content */}
        {isLoading ? (
          <div className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
              <div className="space-y-6">
                <Skeleton className="h-64" />
                <div className="grid grid-cols-2 gap-3">
                  {Array.from({ length: 4 }).map((_, i) => (
                    <Skeleton key={i} className="h-24" />
                  ))}
                </div>
              </div>
              <div className="lg:col-span-2 space-y-6">
                <Skeleton className="h-40" />
                <Skeleton className="h-52" />
                <Skeleton className="h-64" />
              </div>
            </div>
          </div>
        ) : error ? (
          <div className="rounded-2xl border border-border bg-surface-1 p-12 text-center max-w-sm mx-auto">
            <p className="text-4xl mb-4">⚠️</p>
            <p className="text-foreground font-semibold mb-2">
              Couldn't load your profile
            </p>
            <p className="text-muted text-sm mb-6">{error}</p>
            <button
              onClick={() => window.location.reload()}
              className="px-5 py-2.5 rounded-xl bg-primary text-white text-sm font-semibold hover:bg-primary/90 transition-colors"
            >
              Try Again
            </button>
          </div>
        ) : profile ? (
          <AnimatePresence mode="wait">
            {activeTab === "overview" ? (
              <motion.div
                key="overview"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                transition={{ duration: 0.15 }}
              >
                <Overview
                  profile={profile}
                  onEditProfile={() => setActiveTab("settings")}
                />
              </motion.div>
            ) : (
              <motion.div
                key="settings"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                transition={{ duration: 0.15 }}
              >
                <Settings
                  profile={profile}
                  onSaved={(updated) =>
                    setProfile((p) => (p ? { ...p, user: updated } : p))
                  }
                  onCancel={() => setActiveTab("overview")}
                />
              </motion.div>
            )}
          </AnimatePresence>
        ) : null}
      </main>
    </div>
  );
}
