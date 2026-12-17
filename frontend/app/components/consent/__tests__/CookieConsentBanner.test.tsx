// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import {
  CONSENT_STORAGE_KEY,
  ConsentProvider,
  clearStoredConsent,
  writeStoredConsent,
} from "~/lib/consent";
import { CookieConsentBanner } from "~/components/consent/CookieConsentBanner";

vi.mock("motion/react", () => ({
  motion: {
    div: ({ children, ...props }: React.HTMLAttributes<HTMLDivElement>) => (
      <div {...props}>{children}</div>
    ),
  },
  AnimatePresence: ({ children }: { children: React.ReactNode }) => <>{children}</>,
}));

function renderBanner() {
  return render(
    <MemoryRouter>
      <ConsentProvider>
        <CookieConsentBanner />
      </ConsentProvider>
    </MemoryRouter>
  );
}

describe("CookieConsentBanner", () => {
  beforeEach(() => {
    localStorage.clear();
    clearStoredConsent();
  });

  it("renders banner on first visit with link to privacy policy", () => {
    renderBanner();

    expect(
      screen.getByRole("region", { name: /cookie and analytics consent/i })
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /privacy policy/i })).toHaveAttribute(
      "href",
      "/privacy"
    );
    expect(screen.getByRole("button", { name: /reject optional/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /customize/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /accept all/i })).toBeInTheDocument();
  });

  it("persists accept all choice and hides banner", async () => {
    const user = userEvent.setup();
    renderBanner();

    await user.click(screen.getByRole("button", { name: /accept all/i }));

    expect(
      screen.queryByRole("region", { name: /cookie and analytics consent/i })
    ).not.toBeInTheDocument();
    const stored = JSON.parse(localStorage.getItem(CONSENT_STORAGE_KEY)!);
    expect(stored.preferences).toEqual({
      necessary: true,
      analytics: true,
      sessionReplay: true,
    });
  });

  it("persists reject optional choice and hides banner", async () => {
    const user = userEvent.setup();
    renderBanner();

    await user.click(screen.getByRole("button", { name: /reject optional/i }));

    expect(
      screen.queryByRole("region", { name: /cookie and analytics consent/i })
    ).not.toBeInTheDocument();
    const stored = JSON.parse(localStorage.getItem(CONSENT_STORAGE_KEY)!);
    expect(stored.preferences).toEqual({
      necessary: true,
      analytics: false,
      sessionReplay: false,
    });
  });

  it("allows saving granular preferences (analytics on, session replay off)", async () => {
    const user = userEvent.setup();
    renderBanner();

    await user.click(screen.getByRole("button", { name: /customize/i }));

    const analyticsSwitch = screen.getByRole("switch", { name: /product analytics/i });
    const replaySwitch = screen.getByRole("switch", { name: /session replay/i });

    expect(analyticsSwitch).toHaveAttribute("aria-checked", "false");
    expect(replaySwitch).toBeDisabled();

    await user.click(analyticsSwitch);
    expect(analyticsSwitch).toHaveAttribute("aria-checked", "true");
    expect(replaySwitch).toBeEnabled();
    expect(replaySwitch).toHaveAttribute("aria-checked", "false");

    await user.click(screen.getByRole("button", { name: /save preferences/i }));

    const stored = JSON.parse(localStorage.getItem(CONSENT_STORAGE_KEY)!);
    expect(stored.preferences).toEqual({
      necessary: true,
      analytics: true,
      sessionReplay: false,
    });
  });

  it("does not show banner when decision is already persisted and supports revoking via customize", async () => {
    const user = userEvent.setup();
    writeStoredConsent({ analytics: true, sessionReplay: true });

    renderBanner();
    expect(
      screen.queryByRole("region", { name: /cookie and analytics consent/i })
    ).not.toBeInTheDocument();

    // Open preferences modal via global event
    window.dispatchEvent(new CustomEvent("algoquest:open-cookie-settings"));

    const revokeBtn = await screen.findByRole("button", {
      name: /revoke all optional consent/i,
    });
    await user.click(revokeBtn);

    const stored = JSON.parse(localStorage.getItem(CONSENT_STORAGE_KEY)!);
    expect(stored.preferences).toEqual({
      necessary: true,
      analytics: false,
      sessionReplay: false,
    });
  });
});
