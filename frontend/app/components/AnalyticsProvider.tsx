// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useEffect, useRef } from "react";
import { useLocation } from "react-router";
import { useAuth } from "~/lib/auth";
import { DEFAULT_CONSENT_PREFERENCES, useOptionalConsent } from "~/lib/consent";
import {
  identifyUser,
  resetAnalytics,
  syncAnalyticsConsent,
  trackPageview,
} from "~/lib/analytics";

export function AnalyticsProvider({ children }: { children: React.ReactNode }) {
  const location = useLocation();
  const { user, isLoading } = useAuth();
  const consentContext = useOptionalConsent();
  const wasIdentified = useRef(false);

  const hasHydrated = consentContext?.hasHydrated ?? true;
  const preferences = consentContext?.preferences ?? DEFAULT_CONSENT_PREFERENCES;
  const analyticsAllowed = preferences.analytics;

  // Synchronise PostHog lifecycle with consent preferences (never initialises before consent).
  useEffect(() => {
    if (!hasHydrated) return;
    void syncAnalyticsConsent(preferences);
    if (!preferences.analytics) {
      wasIdentified.current = false;
    }
  }, [hasHydrated, preferences]);

  // Runs on initial consented load and on every route change (path or query).
  useEffect(() => {
    if (!hasHydrated || !analyticsAllowed) return;
    trackPageview();
  }, [hasHydrated, analyticsAllowed, location.pathname, location.search]);

  useEffect(() => {
    if (!hasHydrated || !analyticsAllowed || isLoading) return;
    if (user) {
      identifyUser({
        id: user.id,
        email: user.email,
        name: user.name,
      });
      wasIdentified.current = true;
    } else if (wasIdentified.current) {
      resetAnalytics();
      wasIdentified.current = false;
    }
  }, [hasHydrated, analyticsAllowed, user, isLoading]);

  return <>{children}</>;
}
