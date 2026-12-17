// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { describe, it, expect, beforeEach } from "vitest";
import { render, screen, act } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {
  CONSENT_STORAGE_KEY,
  CONSENT_VERSION,
  ConsentProvider,
  clearStoredConsent,
  getConsentPreferences,
  hasAnalyticsConsent,
  hasSessionReplayConsent,
  normalizeConsentPreferences,
  openCookiePreferences,
  readStoredConsent,
  useConsent,
  writeStoredConsent,
} from "~/lib/consent";

function ConsentHarness() {
  const {
    preferences,
    hasDecided,
    isBannerVisible,
    isPreferencesOpen,
    openPreferences,
    closePreferences,
    acceptAll,
    rejectAll,
    savePreferences,
    revokeConsent,
  } = useConsent();

  return (
    <div>
      <span data-testid="decided">{String(hasDecided)}</span>
      <span data-testid="banner">{String(isBannerVisible)}</span>
      <span data-testid="modal">{String(isPreferencesOpen)}</span>
      <span data-testid="analytics">{String(preferences.analytics)}</span>
      <span data-testid="replay">{String(preferences.sessionReplay)}</span>
      <button onClick={acceptAll}>Accept All</button>
      <button onClick={rejectAll}>Reject All</button>
      <button onClick={() => savePreferences({ analytics: true, sessionReplay: false })}>
        Analytics Only
      </button>
      <button onClick={revokeConsent}>Revoke</button>
      <button onClick={openPreferences}>Open</button>
      <button onClick={closePreferences}>Close</button>
    </div>
  );
}

describe("consent store & ConsentProvider", () => {
  beforeEach(() => {
    localStorage.clear();
    clearStoredConsent();
  });

  it("normalizes sessionReplay to false when analytics is false", () => {
    expect(normalizeConsentPreferences({ analytics: false, sessionReplay: true })).toEqual({
      necessary: true,
      analytics: false,
      sessionReplay: false,
    });
  });

  it("returns null and false consent flags when no choice is stored", () => {
    expect(readStoredConsent()).toBeNull();
    expect(getConsentPreferences()).toBeNull();
    expect(hasAnalyticsConsent()).toBe(false);
    expect(hasSessionReplayConsent()).toBe(false);
  });

  it("clears invalid or outdated consent records from localStorage", () => {
    localStorage.setItem(CONSENT_STORAGE_KEY, "{bad-json");
    expect(readStoredConsent()).toBeNull();
    expect(localStorage.getItem(CONSENT_STORAGE_KEY)).toBeNull();

    localStorage.setItem(
      CONSENT_STORAGE_KEY,
      JSON.stringify({
        version: CONSENT_VERSION + 99,
        preferences: { necessary: true, analytics: true, sessionReplay: true },
        updatedAt: new Date().toISOString(),
      })
    );
    expect(readStoredConsent()).toBeNull();
    expect(localStorage.getItem(CONSENT_STORAGE_KEY)).toBeNull();
  });

  it("persists choices and exposes consent helpers", () => {
    writeStoredConsent({ analytics: true, sessionReplay: false });
    expect(hasAnalyticsConsent()).toBe(true);
    expect(hasSessionReplayConsent()).toBe(false);

    const raw = localStorage.getItem(CONSENT_STORAGE_KEY);
    expect(raw).not.toBeNull();
    expect(JSON.parse(raw!).preferences).toEqual({
      necessary: true,
      analytics: true,
      sessionReplay: false,
    });
  });

  it("shows banner when undecided and persists accept/reject/granular/revoke actions", async () => {
    const user = userEvent.setup();
    render(
      <ConsentProvider>
        <ConsentHarness />
      </ConsentProvider>
    );

    expect(screen.getByTestId("decided")).toHaveTextContent("false");
    expect(screen.getByTestId("banner")).toHaveTextContent("true");
    expect(screen.getByTestId("analytics")).toHaveTextContent("false");
    expect(screen.getByTestId("replay")).toHaveTextContent("false");

    await user.click(screen.getByRole("button", { name: "Accept All" }));
    expect(screen.getByTestId("decided")).toHaveTextContent("true");
    expect(screen.getByTestId("banner")).toHaveTextContent("false");
    expect(screen.getByTestId("analytics")).toHaveTextContent("true");
    expect(screen.getByTestId("replay")).toHaveTextContent("true");

    await user.click(screen.getByRole("button", { name: "Analytics Only" }));
    expect(screen.getByTestId("analytics")).toHaveTextContent("true");
    expect(screen.getByTestId("replay")).toHaveTextContent("false");

    await user.click(screen.getByRole("button", { name: "Revoke" }));
    expect(screen.getByTestId("decided")).toHaveTextContent("true");
    expect(screen.getByTestId("analytics")).toHaveTextContent("false");
    expect(screen.getByTestId("replay")).toHaveTextContent("false");
  });

  it("opens preferences via openCookiePreferences custom event", () => {
    render(
      <ConsentProvider>
        <ConsentHarness />
      </ConsentProvider>
    );

    expect(screen.getByTestId("modal")).toHaveTextContent("false");
    act(() => {
      openCookiePreferences();
    });
    expect(screen.getByTestId("modal")).toHaveTextContent("true");
    expect(screen.getByTestId("banner")).toHaveTextContent("false");
  });
});
