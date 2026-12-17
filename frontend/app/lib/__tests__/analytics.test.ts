// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { clearStoredConsent, writeStoredConsent } from "~/lib/consent";

const mockPosthog = {
  init: vi.fn(),
  capture: vi.fn(),
  identify: vi.fn(),
  reset: vi.fn(),
  captureException: vi.fn(),
  group: vi.fn(),
  get_distinct_id: vi.fn(() => "42"),
  get_session_id: vi.fn(() => "sess-1"),
  isFeatureEnabled: vi.fn(() => true),
  opt_in_capturing: vi.fn(),
  opt_out_capturing: vi.fn(),
  has_opted_out_capturing: vi.fn(() => false),
  set_config: vi.fn(),
  startSessionRecording: vi.fn(),
  stopSessionRecording: vi.fn(),
  debug: vi.fn(),
};

vi.mock("posthog-js", () => ({
  default: mockPosthog,
}));

import {
  AnalyticsEvent,
  __resetAnalyticsForTests,
  apiHeaders,
  captureError,
  identifyUser,
  initAnalytics,
  isFeatureEnabled,
  resetAnalytics,
  syncAnalyticsConsent,
  track,
  trackPageview,
} from "~/lib/analytics";

describe("privacy-safe PostHog analytics wrapper", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
    clearStoredConsent();
    __resetAnalyticsForTests();
    vi.stubEnv("VITE_POSTHOG_KEY", "phc_test_key");
    vi.stubEnv("VITE_POSTHOG_HOST", "/ingest");
    vi.stubEnv("VITE_POSTHOG_RECORDINGS", "true");
    vi.stubEnv("VITE_POSTHOG_IDENTIFY_PII", "false");
    mockPosthog.get_distinct_id.mockReturnValue("42");
    mockPosthog.has_opted_out_capturing.mockReturnValue(false);
  });

  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it("does not initialize PostHog or send any events before consent", async () => {
    const client = await initAnalytics();
    track(AnalyticsEvent.CTA_CLICKED, { cta: "enroll" });
    trackPageview("https://example.com");
    identifyUser({ id: 42, email: "alice@example.com", name: "Alice" });
    captureError(new Error("boom"));

    expect(client).toBeNull();
    expect(mockPosthog.init).not.toHaveBeenCalled();
    expect(mockPosthog.capture).not.toHaveBeenCalled();
    expect(mockPosthog.identify).not.toHaveBeenCalled();
    expect(mockPosthog.captureException).not.toHaveBeenCalled();
    expect(apiHeaders()).toEqual({});
    expect(isFeatureEnabled("flag-x")).toBe(false);
  });

  it("does not initialize PostHog when optional consent is rejected", async () => {
    writeStoredConsent({ analytics: false, sessionReplay: false });
    const client = await initAnalytics();
    track(AnalyticsEvent.COHORT_VIEWED);

    expect(client).toBeNull();
    expect(mockPosthog.init).not.toHaveBeenCalled();
    expect(mockPosthog.capture).not.toHaveBeenCalled();
  });

  it("initializes PostHog with privacy-safe defaults and replay masking once analytics consent is granted", async () => {
    writeStoredConsent({ analytics: true, sessionReplay: false });

    const client = await initAnalytics();
    expect(client).toBe(mockPosthog);
    expect(mockPosthog.init).toHaveBeenCalledTimes(1);

    const [key, config] = mockPosthog.init.mock.calls[0];
    expect(key).toBe("phc_test_key");
    expect(config).toMatchObject({
      api_host: "/ingest",
      opt_out_capturing_by_default: true,
      person_profiles: "identified_only",
      capture_pageview: false,
      respect_dnt: true,
      mask_personal_data_properties: true,
      disable_session_recording: true,
      session_recording: {
        maskAllInputs: true,
        recordHeaders: false,
        recordBody: false,
      },
    });
    expect(config.session_recording.maskTextSelector).toContain("[data-ph-mask]");
    expect(config.session_recording.blockSelector).toContain("[data-ph-block]");
    expect(mockPosthog.opt_in_capturing).toHaveBeenCalled();
  });

  it("enables session recording only when both env config and sessionReplay consent are true", async () => {
    writeStoredConsent({ analytics: true, sessionReplay: true });
    await initAnalytics();

    const [, config] = mockPosthog.init.mock.calls[0];
    expect(config.disable_session_recording).toBe(false);
  });

  it("omits PII from identifyUser by default and includes it only when VITE_POSTHOG_IDENTIFY_PII is true", async () => {
    writeStoredConsent({ analytics: true, sessionReplay: false });
    await initAnalytics();
    mockPosthog.get_distinct_id.mockReturnValue("anon-1");

    identifyUser({ id: 42, email: "alice@example.com", name: "Alice" });
    expect(mockPosthog.identify).toHaveBeenCalledWith("42");

    mockPosthog.identify.mockClear();
    vi.stubEnv("VITE_POSTHOG_IDENTIFY_PII", "true");
    identifyUser({ id: 42, email: "alice@example.com", name: "Alice" });
    expect(mockPosthog.identify).toHaveBeenCalledWith("42", {
      email: "alice@example.com",
      name: "Alice",
    });
  });

  it("stops recording, resets persistence, and opts out immediately when consent is revoked", async () => {
    writeStoredConsent({ analytics: true, sessionReplay: true });
    await initAnalytics();

    expect(apiHeaders()).toEqual({
      "X-POSTHOG-DISTINCT-ID": "42",
      "X-POSTHOG-SESSION-ID": "sess-1",
    });

    writeStoredConsent({ analytics: false, sessionReplay: false });
    await syncAnalyticsConsent({
      necessary: true,
      analytics: false,
      sessionReplay: false,
    });

    expect(mockPosthog.stopSessionRecording).toHaveBeenCalled();
    expect(mockPosthog.set_config).toHaveBeenCalledWith(
      expect.objectContaining({
        disable_session_recording: true,
        autocapture: false,
      })
    );
    expect(mockPosthog.reset).toHaveBeenCalled();
    expect(mockPosthog.opt_out_capturing).toHaveBeenCalled();
    expect(apiHeaders()).toEqual({});

    mockPosthog.capture.mockClear();
    track(AnalyticsEvent.CTA_CLICKED);
    expect(mockPosthog.capture).not.toHaveBeenCalled();
  });

  it("re-enables capturing on logout reset when analytics consent remains active", async () => {
    writeStoredConsent({ analytics: true, sessionReplay: false });
    await initAnalytics();
    mockPosthog.opt_in_capturing.mockClear();

    resetAnalytics();
    expect(mockPosthog.reset).toHaveBeenCalled();
    expect(mockPosthog.opt_in_capturing).toHaveBeenCalled();
  });
});
