// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useEffect, useState } from "react";
import { Link } from "react-router";
import { Shield, SlidersHorizontal, Lock, BarChart3, Video } from "lucide-react";
import { Button, Modal } from "~/components/ui";
import { useConsent } from "~/lib/consent";
import { cn } from "~/lib/utils";

interface ToggleSwitchProps {
  id: string;
  checked: boolean;
  disabled?: boolean;
  labelId: string;
  onChange: (next: boolean) => void;
}

function ToggleSwitch({
  id,
  checked,
  disabled = false,
  labelId,
  onChange,
}: ToggleSwitchProps) {
  return (
    <button
      id={id}
      type="button"
      role="switch"
      aria-checked={checked}
      aria-labelledby={labelId}
      disabled={disabled}
      onClick={() => {
        if (!disabled) onChange(!checked);
      }}
      className={cn(
        "relative inline-flex h-6 w-11 shrink-0 items-center rounded-full border transition-colors duration-200",
        "focus:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-surface-1",
        checked
          ? "bg-primary border-primary"
          : "bg-surface-3 border-border",
        disabled && "opacity-50 cursor-not-allowed"
      )}
    >
      <span
        className={cn(
          "inline-block h-4 w-4 transform rounded-full bg-white shadow transition-transform duration-200",
          checked ? "translate-x-5" : "translate-x-1"
        )}
      />
    </button>
  );
}

export function CookieConsentBanner() {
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

  const [draftAnalytics, setDraftAnalytics] = useState(preferences.analytics);
  const [draftReplay, setDraftReplay] = useState(preferences.sessionReplay);

  useEffect(() => {
    if (isPreferencesOpen) {
      setDraftAnalytics(preferences.analytics);
      setDraftReplay(preferences.sessionReplay);
    }
  }, [isPreferencesOpen, preferences.analytics, preferences.sessionReplay]);

  const handleToggleAnalytics = (next: boolean) => {
    setDraftAnalytics(next);
    if (!next) {
      setDraftReplay(false);
    }
  };

  const handleToggleReplay = (next: boolean) => {
    if (next && !draftAnalytics) {
      setDraftAnalytics(true);
    }
    setDraftReplay(next);
  };

  const handleSave = () => {
    savePreferences({
      analytics: draftAnalytics,
      sessionReplay: draftAnalytics && draftReplay,
    });
  };

  const hasAnyOptionalConsent =
    hasDecided && (preferences.analytics || preferences.sessionReplay);

  return (
    <>
      {isBannerVisible && (
        <aside
          role="region"
          aria-label="Cookie and analytics consent"
          className="fixed bottom-4 left-4 right-4 md:right-auto md:left-6 md:max-w-lg z-[60]"
        >
          <div className="rounded-2xl border border-border bg-surface-1/95 backdrop-blur-md p-5 shadow-2xl">
            <div className="flex items-start gap-3">
              <div className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-primary/15 text-primary">
                <Shield className="h-4 w-4" aria-hidden="true" />
              </div>
              <div className="min-w-0 flex-1">
                <h2 className="text-sm font-semibold text-foreground">
                  Your privacy choices
                </h2>
                <p className="mt-1 text-xs leading-relaxed text-muted">
                  We use essential storage to keep sign-in and security working.
                  Optional product analytics and masked session replay only load
                  after you consent, and you can change or revoke your choice at
                  any time. Read our{" "}
                  <Link
                    to="/privacy"
                    className="font-medium text-primary underline underline-offset-2 hover:text-primary-hover"
                  >
                    Privacy Policy
                  </Link>
                  .
                </p>
              </div>
            </div>

            <div className="mt-4 flex flex-wrap items-center justify-end gap-2">
              <Button
                type="button"
                variant="secondary"
                size="sm"
                onClick={rejectAll}
              >
                Reject optional
              </Button>
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={openPreferences}
                className="border border-border"
              >
                <SlidersHorizontal className="h-3.5 w-3.5" aria-hidden="true" />
                Customize
              </Button>
              <Button
                type="button"
                variant="primary"
                size="sm"
                onClick={acceptAll}
              >
                Accept all
              </Button>
            </div>
          </div>
        </aside>
      )}

      <Modal
        isOpen={isPreferencesOpen}
        onClose={closePreferences}
        size="lg"
        title="Cookie & Privacy Preferences"
        description="Manage optional analytics and session replay settings. No analytics requests are sent without your consent."
      >
        <div className="space-y-4">
          {/* Strictly necessary */}
          <div className="rounded-xl border border-border bg-surface-2/70 p-4">
            <div className="flex items-start justify-between gap-4">
              <div className="flex items-start gap-3">
                <Lock className="mt-0.5 h-4 w-4 shrink-0 text-muted" aria-hidden="true" />
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-semibold text-foreground">
                      Strictly Necessary
                    </span>
                    <span className="rounded-full bg-surface-3 px-2 py-0.5 text-[11px] font-medium text-muted">
                      Always active
                    </span>
                  </div>
                  <p className="mt-1 text-xs leading-relaxed text-muted">
                    Required for authentication, device security, theme
                    preferences, and remembering your consent choices.
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* Product analytics */}
          <div className="rounded-xl border border-border bg-surface-2/70 p-4">
            <div className="flex items-start justify-between gap-4">
              <div className="flex items-start gap-3">
                <BarChart3 className="mt-0.5 h-4 w-4 shrink-0 text-primary" aria-hidden="true" />
                <div>
                  <label
                    id="consent-analytics-label"
                    htmlFor="consent-analytics-switch"
                    className="block text-sm font-semibold text-foreground cursor-pointer"
                  >
                    Product Analytics
                  </label>
                  <p className="mt-1 text-xs leading-relaxed text-muted">
                    Helps us measure page views, feature usage, and client-side
                    errors without sending personal profile attributes.
                  </p>
                </div>
              </div>
              <ToggleSwitch
                id="consent-analytics-switch"
                labelId="consent-analytics-label"
                checked={draftAnalytics}
                onChange={handleToggleAnalytics}
              />
            </div>
          </div>

          {/* Session replay */}
          <div className="rounded-xl border border-border bg-surface-2/70 p-4">
            <div className="flex items-start justify-between gap-4">
              <div className="flex items-start gap-3">
                <Video className="mt-0.5 h-4 w-4 shrink-0 text-primary" aria-hidden="true" />
                <div>
                  <label
                    id="consent-replay-label"
                    htmlFor="consent-replay-switch"
                    className="block text-sm font-semibold text-foreground cursor-pointer"
                  >
                    Session Replay (Masked)
                  </label>
                  <p className="mt-1 text-xs leading-relaxed text-muted">
                    Records anonymized UI interaction replays to debug visual
                    issues. All form inputs and personal information are masked.
                  </p>
                  {!draftAnalytics && (
                    <p className="mt-1 text-[11px] text-muted-foreground">
                      Enable Product Analytics to allow masked session replay.
                    </p>
                  )}
                </div>
              </div>
              <ToggleSwitch
                id="consent-replay-switch"
                labelId="consent-replay-label"
                checked={draftReplay}
                disabled={!draftAnalytics}
                onChange={handleToggleReplay}
              />
            </div>
          </div>

          <div className="flex items-center justify-between pt-1 text-xs text-muted">
            <span>
              Learn more in our{" "}
              <Link
                to="/privacy"
                onClick={closePreferences}
                className="font-medium text-primary underline underline-offset-2 hover:text-primary-hover"
              >
                Privacy Policy
              </Link>
              .
            </span>
            {hasAnyOptionalConsent && (
              <button
                type="button"
                onClick={revokeConsent}
                className="font-medium text-muted hover:text-foreground underline underline-offset-2"
              >
                Revoke all optional consent
              </button>
            )}
          </div>

          <div className="flex flex-wrap items-center justify-end gap-2 border-t border-border pt-4">
            <Button
              type="button"
              variant="secondary"
              size="sm"
              onClick={rejectAll}
            >
              Reject all
            </Button>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={handleSave}
            >
              Save preferences
            </Button>
            <Button
              type="button"
              variant="primary"
              size="sm"
              onClick={acceptAll}
            >
              Accept all
            </Button>
          </div>
        </div>
      </Modal>
    </>
  );
}
