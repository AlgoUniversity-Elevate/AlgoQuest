// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { ConsentProvider, clearStoredConsent, useConsent } from "~/lib/consent";
import { AnalyticsProvider } from "~/components/AnalyticsProvider";

const syncAnalyticsConsent = vi.fn().mockResolvedValue(null);
const trackPageview = vi.fn();
const identifyUser = vi.fn();
const resetAnalytics = vi.fn();

vi.mock("~/lib/analytics", () => ({
  syncAnalyticsConsent: (...args: unknown[]) => syncAnalyticsConsent(...args),
  trackPageview: (...args: unknown[]) => trackPageview(...args),
  identifyUser: (...args: unknown[]) => identifyUser(...args),
  resetAnalytics: (...args: unknown[]) => resetAnalytics(...args),
}));

let authState: { user: { id: number; email: string; name: string } | null; isLoading: boolean } = {
  user: null,
  isLoading: false,
};

vi.mock("~/lib/auth", () => ({
  useAuth: () => authState,
}));

function ConsentControls() {
  const { acceptAll, revokeConsent } = useConsent();
  return (
    <div>
      <button onClick={acceptAll}>Accept</button>
      <button onClick={revokeConsent}>Revoke</button>
    </div>
  );
}

describe("AnalyticsProvider consent integration", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
    clearStoredConsent();
    authState = {
      user: { id: 7, email: "student@example.com", name: "Student" },
      isLoading: false,
    };
  });

  it("defers pageview and identify until analytics consent is granted, and revokes cleanly", async () => {
    const user = userEvent.setup();

    render(
      <MemoryRouter>
        <ConsentProvider>
          <AnalyticsProvider>
            <ConsentControls />
          </AnalyticsProvider>
        </ConsentProvider>
      </MemoryRouter>
    );

    expect(syncAnalyticsConsent).toHaveBeenCalledWith({
      necessary: true,
      analytics: false,
      sessionReplay: false,
    });
    expect(trackPageview).not.toHaveBeenCalled();
    expect(identifyUser).not.toHaveBeenCalled();

    await user.click(screen.getByRole("button", { name: "Accept" }));

    expect(syncAnalyticsConsent).toHaveBeenLastCalledWith({
      necessary: true,
      analytics: true,
      sessionReplay: true,
    });
    expect(trackPageview).toHaveBeenCalledTimes(1);
    expect(identifyUser).toHaveBeenCalledWith({
      id: 7,
      email: "student@example.com",
      name: "Student",
    });

    await user.click(screen.getByRole("button", { name: "Revoke" }));
    expect(syncAnalyticsConsent).toHaveBeenLastCalledWith({
      necessary: true,
      analytics: false,
      sessionReplay: false,
    });
  });
});
