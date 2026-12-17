// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useEffect, useState } from "react";
import { Modal } from "~/components/ui";
import { LoginForm } from "./LoginForm";
import { SignupForm } from "./SignupForm";
import { cn } from "~/lib/utils";
import { AnalyticsEvent, track } from "~/lib/analytics";

type AuthMode = "login" | "signup";

interface AuthModalProps {
  isOpen: boolean;
  onClose: () => void;
  initialMode?: AuthMode;
}

export function AuthModal({ isOpen, onClose, initialMode = "login" }: AuthModalProps) {
  const [mode, setMode] = useState<AuthMode>(initialMode);

  useEffect(() => {
    if (isOpen) track(AnalyticsEvent.AUTH_MODAL_OPENED, { initial_mode: initialMode });
  }, [isOpen]);

  const handleSuccess = () => {
    onClose();
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      ariaLabel="Authentication"
      size="sm"
    >
      {/* Tab Switcher */}
      <div role="tablist" aria-label="Authentication mode" className="flex rounded-xl bg-surface-2 p-1 mb-6">
        <button
          type="button"
          role="tab"
          aria-selected={mode === "login"}
          onClick={() => setMode("login")}
          className={cn(
            "flex-1 py-2.5 px-4 rounded-lg text-sm font-medium transition-all focus:outline-none focus-visible:ring-2 focus-visible:ring-primary",
            mode === "login"
              ? "bg-surface-1 text-foreground shadow-sm"
              : "text-muted hover:text-foreground"
          )}
        >
          Sign In
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={mode === "signup"}
          onClick={() => setMode("signup")}
          className={cn(
            "flex-1 py-2.5 px-4 rounded-lg text-sm font-medium transition-all focus:outline-none focus-visible:ring-2 focus-visible:ring-primary",
            mode === "signup"
              ? "bg-surface-1 text-foreground shadow-sm"
              : "text-muted hover:text-foreground"
          )}
        >
          Sign Up
        </button>
      </div>

      {/* Forms */}
      {mode === "login" ? (
        <LoginForm
          onSuccess={handleSuccess}
          onSwitchToSignup={() => setMode("signup")}
        />
      ) : (
        <SignupForm
          onSuccess={handleSuccess}
          onSwitchToLogin={() => setMode("login")}
        />
      )}
    </Modal>
  );
}
