// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0

import type { PostHog } from "posthog-js";

const POSTHOG_KEY = import.meta.env.VITE_POSTHOG_KEY as string | undefined;

const POSTHOG_HOST = (import.meta.env.VITE_POSTHOG_HOST as string | undefined) || "https://us.i.posthog.com";
const POSTHOG_UI_HOST = (import.meta.env.VITE_POSTHOG_UI_HOST as string | undefined) || "https://us.posthog.com";
const RECORDINGS_ENABLED = (import.meta.env.VITE_POSTHOG_RECORDINGS as string | undefined) === "true";

/** Event catalogue (object_action, snake_case, past tense). Keep in sync with backend/analytics/events.py. */
export const AnalyticsEvent = {
  // Acquisition / marketing
  CTA_CLICKED: "cta_clicked",
  COHORT_VIEWED: "cohort_viewed",
  FAQ_TOGGLED: "faq_toggled",
  VIDEO_HERO_PLAYED: "video_hero_played",
  // Auth funnel (client side; outcomes are captured by the backend)
  AUTH_MODAL_OPENED: "auth_modal_opened",
  AUTH_SUBMITTED: "auth_submitted",
  AUTH_FAILED: "auth_failed",
  DEVICE_BLOCKED_SHOWN: "device_blocked_shown",
  // Checkout funnel
  CHECKOUT_STARTED: "checkout_started",
  CHECKOUT_OPENED: "checkout_opened",
  CHECKOUT_DISMISSED: "checkout_dismissed",
  CHECKOUT_FAILED: "checkout_failed",
  CHECKOUT_COMPLETED: "checkout_completed",
  // Learning
  LESSON_VIEWED: "lesson_viewed",
  LESSON_VIDEO_STARTED: "lesson_video_started",
  LESSON_VIDEO_PAUSED: "lesson_video_paused",
  LESSON_VIDEO_COMPLETED: "lesson_video_completed",
  AI_ASSISTANT_OPENED: "ai_assistant_opened",
  // Discovery
  SEARCH_PERFORMED: "search_performed",
  SEARCH_RESULT_CLICKED: "search_result_clicked",
  // Showcase
  SHOWCASE_PROJECT_VIEWED: "showcase_project_viewed",
  SHOWCASE_SUBMIT_OPENED: "showcase_submit_opened",
  // Profile / settings
  PROFILE_UPDATED: "profile_updated",
  THEME_CHANGED: "theme_changed",
  // Health
  API_ERROR: "api_error",
  SECURITY_EVENT_DETECTED: "security_event_detected",
} as const;

export type AnalyticsEventName = (typeof AnalyticsEvent)[keyof typeof AnalyticsEvent];
export type EventProps = Record<string, unknown>;

let client: PostHog | null = null;
let initPromise: Promise<PostHog | null> | null = null;
// Events fired before posthog-js finished loading are queued, then flushed.
const pending: Array<(ph: PostHog) => void> = [];

export const isAnalyticsEnabled = () => typeof window !== "undefined" && !!POSTHOG_KEY;

function run(fn: (ph: PostHog) => void) {
  if (!isAnalyticsEnabled()) return;
  if (client) {
    try {
      fn(client);
    } catch {
      /* analytics must never break the app */
    }
  } else {
    pending.push(fn);
  }
}

/** Load and initialise PostHog once, client-side only. Safe to call repeatedly. */
export function initAnalytics(): Promise<PostHog | null> {
  if (!isAnalyticsEnabled()) return Promise.resolve(null);
  if (initPromise) return initPromise;

  // Dynamic import keeps posthog-js out of the SSR bundle and the critical path.
  initPromise = import("posthog-js")
    .then(({ default: posthog }) => {
      posthog.init(POSTHOG_KEY!, {
        api_host: POSTHOG_HOST,
        ui_host: POSTHOG_UI_HOST,
        defaults: "2025-05-24",
        // Only build person profiles for logged-in students; anonymous traffic stays cheap.
        person_profiles: "identified_only",
        // SPA: page views are fired manually from AnalyticsProvider on route change.
        capture_pageview: false,
        capture_pageleave: true,
        capture_exceptions: true,
        autocapture: true,
        respect_dnt: true,
        disable_session_recording: !RECORDINGS_ENABLED,
        session_recording: {
          maskAllInputs: true,
          maskTextSelector: "[data-ph-mask]",
          blockSelector: "[data-ph-block]",
        },
        loaded: (ph) => {
          if (import.meta.env.DEV) ph.debug(false);
        },
      });
      client = posthog;
      while (pending.length) {
        try {
          pending.shift()!(posthog);
        } catch {
          /* ignore */
        }
      }
      return posthog;
    })
    .catch(() => null);
  return initPromise;
}

export function track(event: AnalyticsEventName | (string & {}), properties?: EventProps) {
  run((ph) => ph.capture(event, properties));
}

export function trackPageview(url?: string) {
  run((ph) => ph.capture("$pageview", url ? { $current_url: url } : undefined));
}

export interface AnalyticsUser {
  id: number | string;
  email?: string;
  name?: string;
}

/** Link the browser to the backend's person (distinct_id = user pk). */
export function identifyUser(user: AnalyticsUser) {
  run((ph) => {
    const id = String(user.id);
    if (ph.get_distinct_id() === id) return;
    ph.identify(id, {
      ...(user.email ? { email: user.email } : {}),
      ...(user.name ? { name: user.name } : {}),
    });
  });
}

/** Call on logout so the next visitor on this device is a fresh anonymous person. */
export function resetAnalytics() {
  run((ph) => ph.reset());
}

export function captureError(error: unknown, properties?: EventProps) {
  run((ph) => ph.captureException(error instanceof Error ? error : new Error(String(error)), properties));
}

export function setGroup(type: "cohort", key: string, properties?: EventProps) {
  run((ph) => ph.group(type, key, properties));
}

/** Headers that let Django attach server events to this browser's person + session. */
export function apiHeaders(): Record<string, string> {
  if (!client) return {};
  try {
    const headers: Record<string, string> = { "X-POSTHOG-DISTINCT-ID": client.get_distinct_id() };
    const sessionId = client.get_session_id();
    if (sessionId) headers["X-POSTHOG-SESSION-ID"] = sessionId;
    return headers;
  } catch {
    return {};
  }
}

export function isFeatureEnabled(flag: string): boolean {
  return !!client?.isFeatureEnabled(flag);
}
