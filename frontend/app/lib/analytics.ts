// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0

import type { PostHog } from "posthog-js";
import {
  getConsentPreferences,
  hasAnalyticsConsent,
  hasSessionReplayConsent,
  type ConsentPreferences,
} from "~/lib/consent";

const getPostHogKey = () => import.meta.env.VITE_POSTHOG_KEY as string | undefined;
const getPostHogHost = () =>
  (import.meta.env.VITE_POSTHOG_HOST as string | undefined) || "https://us.i.posthog.com";
const getPostHogUiHost = () =>
  (import.meta.env.VITE_POSTHOG_UI_HOST as string | undefined) || "https://us.posthog.com";
const isRecordingsConfigEnabled = () =>
  (import.meta.env.VITE_POSTHOG_RECORDINGS as string | undefined) === "true";
const isIdentifyPiiEnabled = () =>
  (import.meta.env.VITE_POSTHOG_IDENTIFY_PII as string | undefined) === "true";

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
// Events fired while posthog-js is dynamically importing (post-consent) are queued, then flushed.
const pending: Array<(ph: PostHog) => void> = [];

export const isAnalyticsEnabled = () =>
  typeof window !== "undefined" && Boolean(getPostHogKey());

export const canCaptureAnalytics = () =>
  isAnalyticsEnabled() && hasAnalyticsConsent();

export const isSessionReplayAllowed = () =>
  canCaptureAnalytics() && isRecordingsConfigEnabled() && hasSessionReplayConsent();

function flushPending(ph: PostHog) {
  while (pending.length) {
    const fn = pending.shift();
    if (!fn) continue;
    try {
      fn(ph);
    } catch {
      /* analytics must never break the app */
    }
  }
}

function clearPending() {
  pending.length = 0;
}

function run(fn: (ph: PostHog) => void) {
  if (!canCaptureAnalytics()) {
    clearPending();
    return;
  }
  if (client) {
    if (client.has_opted_out_capturing?.()) return;
    try {
      fn(client);
    } catch {
      /* analytics must never break the app */
    }
  } else if (initPromise) {
    pending.push(fn);
  }
}

function applyConsentToClient(ph: PostHog, preferences: ConsentPreferences) {
  if (!preferences.analytics) {
    clearPending();
    try {
      ph.stopSessionRecording?.();
      ph.set_config({
        disable_session_recording: true,
        autocapture: false,
        capture_pageleave: false,
        capture_exceptions: false,
      });
      ph.reset();
      ph.opt_out_capturing();
    } catch {
      /* analytics must never break the app */
    }
    return;
  }

  const replayActive = isRecordingsConfigEnabled() && preferences.sessionReplay;
  try {
    ph.opt_in_capturing();
    ph.set_config({
      autocapture: true,
      capture_pageleave: true,
      capture_exceptions: true,
      disable_session_recording: !replayActive,
    });
    if (replayActive) {
      ph.startSessionRecording?.();
    } else {
      ph.stopSessionRecording?.();
    }
  } catch {
    /* analytics must never break the app */
  }
}

/**
 * Load and initialise PostHog once, client-side only, and strictly after
 * analytics consent has been granted. Safe to call repeatedly.
 */
export function initAnalytics(): Promise<PostHog | null> {
  if (!canCaptureAnalytics()) return Promise.resolve(null);
  if (client) {
    const prefs = getConsentPreferences();
    if (prefs) applyConsentToClient(client, prefs);
    return Promise.resolve(client);
  }
  if (initPromise) return initPromise;

  const key = getPostHogKey();
  if (!key) return Promise.resolve(null);

  // Dynamic import keeps posthog-js out of the SSR bundle and ensures zero
  // analytics network requests occur before explicit user consent.
  initPromise = import("posthog-js")
    .then(({ default: posthog }) => {
      // Re-check consent in case user rejected/revoked while chunk was loading.
      if (!hasAnalyticsConsent()) {
        clearPending();
        initPromise = null;
        return null;
      }

      const replayActive = isSessionReplayAllowed();

      posthog.init(key, {
        api_host: getPostHogHost(),
        ui_host: getPostHogUiHost(),
        defaults: "2025-05-24",
        // Stay opted out until explicitly confirmed after init.
        opt_out_capturing_by_default: true,
        opt_out_capturing_persistence_type: "localStorage",
        // Only build person profiles for logged-in students; anonymous traffic stays cheap.
        person_profiles: "identified_only",
        // SPA: page views are fired manually from AnalyticsProvider on route change.
        capture_pageview: false,
        capture_pageleave: true,
        capture_exceptions: true,
        autocapture: true,
        respect_dnt: true,
        // Mask sensitive URL parameters and avoid capturing raw PII via autocapture/replay.
        mask_personal_data_properties: true,
        custom_personal_data_properties: [
          "email",
          "phone",
          "name",
          "token",
          "otp",
          "password",
          "reset_token",
        ],
        disable_session_recording: !replayActive,
        session_recording: {
          maskAllInputs: true,
          maskInputOptions: {
            password: true,
            email: true,
            tel: true,
            text: true,
            textarea: true,
            select: true,
          },
          maskTextSelector: "[data-ph-mask], .ph-mask, [data-pii]",
          blockSelector: "[data-ph-block], .ph-no-capture",
          recordHeaders: false,
          recordBody: false,
        },
        loaded: (ph) => {
          if (import.meta.env.DEV) ph.debug(false);
          if (hasAnalyticsConsent()) {
            ph.opt_in_capturing();
          } else {
            ph.opt_out_capturing();
          }
        },
      });

      client = posthog;
      if (hasAnalyticsConsent()) {
        posthog.opt_in_capturing();
        flushPending(posthog);
      } else {
        applyConsentToClient(posthog, {
          necessary: true,
          analytics: false,
          sessionReplay: false,
        });
      }
      return posthog;
    })
    .catch(() => {
      initPromise = null;
      return null;
    });
  return initPromise;
}

/**
 * Synchronise runtime PostHog state with updated user consent preferences.
 * When analytics consent is revoked, stops recording, resets identity/cookies,
 * and opts out of all capturing immediately.
 */
export function syncAnalyticsConsent(preferences: ConsentPreferences): Promise<PostHog | null> {
  if (!isAnalyticsEnabled()) {
    clearPending();
    return Promise.resolve(null);
  }
  if (!preferences.analytics) {
    clearPending();
    if (client) {
      applyConsentToClient(client, preferences);
    }
    return Promise.resolve(null);
  }
  if (client) {
    applyConsentToClient(client, preferences);
    return Promise.resolve(client);
  }
  return initAnalytics();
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
    if (isIdentifyPiiEnabled()) {
      ph.identify(id, {
        ...(user.email ? { email: user.email } : {}),
        ...(user.name ? { name: user.name } : {}),
      });
    } else {
      ph.identify(id);
    }
  });
}

/** Call on logout so the next visitor on this device is a fresh anonymous person. */
export function resetAnalytics() {
  run((ph) => {
    ph.reset();
    if (hasAnalyticsConsent()) {
      ph.opt_in_capturing();
    }
  });
}

export function captureError(error: unknown, properties?: EventProps) {
  run((ph) => ph.captureException(error instanceof Error ? error : new Error(String(error)), properties));
}

export function setGroup(type: "cohort", key: string, properties?: EventProps) {
  run((ph) => ph.group(type, key, properties));
}

/** Headers that let Django attach server events to this browser's person + session. */
export function apiHeaders(): Record<string, string> {
  if (!client || !canCaptureAnalytics() || client.has_opted_out_capturing?.()) return {};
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
  if (!canCaptureAnalytics()) return false;
  return !!client?.isFeatureEnabled(flag);
}

/** Reset internal module state for unit tests. */
export function __resetAnalyticsForTests() {
  client = null;
  initPromise = null;
  clearPending();
}
