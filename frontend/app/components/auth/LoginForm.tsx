// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router";
import { Eye, EyeOff } from "lucide-react";
import { Button, Input } from "~/components/ui";
import { useAuth } from "~/lib/auth";
import { AnalyticsEvent, track } from "~/lib/analytics";
import { useToast } from "~/lib/toast";
import { ApiError } from "~/lib/api";
import { DeviceBlockedModal } from "~/components/auth/DeviceBlockedModal";

const OTP_RESEND_COOLDOWN_SECONDS = 60;

interface LoginFormProps {
  onSuccess?: () => void;
  onSwitchToSignup?: () => void;
}

interface DeviceBlockedInfo {
  supportEmail: string;
  canSubmitTransferRequest: boolean;
  transferTicket: string;
}

export function LoginForm({ onSuccess, onSwitchToSignup }: LoginFormProps) {
  const { login, requestOtp, loginWithOtp } = useAuth();
  const toast = useToast();
  const [loginMethod, setLoginMethod] = useState<"password" | "otp">("password");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [deviceBlocked, setDeviceBlocked] = useState<DeviceBlockedInfo | null>(null);

  const [otpSent, setOtpSent] = useState(false);
  const [otpCode, setOtpCode] = useState("");
  const [otpCooldown, setOtpCooldown] = useState(0);

  const handleDeviceMismatch = (err: ApiError) => {
    setDeviceBlocked({
      supportEmail: String(err.data.support_email ?? "support@example.com"),
      canSubmitTransferRequest: Boolean(err.data.can_submit_transfer_request),
      transferTicket: String(err.data.transfer_ticket ?? ""),
    });
  };

  useEffect(() => {
    if (otpCooldown <= 0) return;
    const timer = setInterval(() => setOtpCooldown((s) => Math.max(0, s - 1)), 1000);
    return () => clearInterval(timer);
  }, [otpCooldown]);

  const switchToOtp = () => {
    setLoginMethod("otp");
    setOtpSent(false);
    setOtpCode("");
  };

  const switchToPassword = () => {
    setLoginMethod("password");
    setOtpSent(false);
    setOtpCode("");
  };

  const handlePasswordSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setIsLoading(true);

    track(AnalyticsEvent.AUTH_SUBMITTED, { flow: "login", method: "password" });
    try {
      await login(email.trim().toLowerCase(), password);
      toast.success("Welcome back!");
      onSuccess?.();
    } catch (err) {
      track(AnalyticsEvent.AUTH_FAILED, { flow: "login", method: "password", status: err instanceof ApiError ? err.status : undefined, code: err instanceof ApiError ? err.code : undefined });
      if (err instanceof ApiError && err.code === "DEVICE_MISMATCH") {
        handleDeviceMismatch(err);
      } else {
        toast.error(err instanceof Error ? err.message : "Login failed");
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleSendOtp = async (e: FormEvent) => {
    e.preventDefault();
    const normalizedEmail = email.trim().toLowerCase();
    if (!normalizedEmail || otpCooldown > 0) return;
    setIsLoading(true);

    track(AnalyticsEvent.AUTH_SUBMITTED, { flow: "login", method: "otp_request" });
    try {
      await requestOtp(normalizedEmail);
      toast.success("If an account exists with that email, a code has been sent.");
      setOtpSent(true);
      setOtpCooldown(OTP_RESEND_COOLDOWN_SECONDS);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Couldn't send code. Try again.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleVerifyOtp = async (e: FormEvent) => {
    e.preventDefault();
    setIsLoading(true);

    track(AnalyticsEvent.AUTH_SUBMITTED, { flow: "login", method: "otp_verify" });
    try {
      await loginWithOtp(email.trim().toLowerCase(), otpCode);
      toast.success("Welcome back!");
      onSuccess?.();
    } catch (err) {
      track(AnalyticsEvent.AUTH_FAILED, { flow: "login", method: "otp_verify", status: err instanceof ApiError ? err.status : undefined, code: err instanceof ApiError ? err.code : undefined });
      if (err instanceof ApiError && err.code === "DEVICE_MISMATCH") {
        handleDeviceMismatch(err);
      } else {
        toast.error(err instanceof Error ? err.message : "Invalid or expired code");
      }
    } finally {
      setIsLoading(false);
    }
  };

  const deviceBlockedModal = deviceBlocked && (
    <DeviceBlockedModal
      isOpen
      onClose={() => setDeviceBlocked(null)}
      supportEmail={deviceBlocked.supportEmail}
      canSubmitTransferRequest={deviceBlocked.canSubmitTransferRequest}
      transferTicket={deviceBlocked.transferTicket}
    />
  );

  if (loginMethod === "otp") {
    return (
      <>
      <form onSubmit={otpSent ? handleVerifyOtp : handleSendOtp} className="space-y-4">
        <Input
          type="email"
          label="Email"
          placeholder="you@example.com"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
          autoComplete="email"
          disabled={otpSent}
        />

        {otpSent && (
          <Input
            type="text"
            label="One-time code"
            placeholder="6-digit code"
            value={otpCode}
            onChange={(e) => setOtpCode(e.target.value.replace(/\D/g, ""))}
            required
            autoComplete="one-time-code"
            inputMode="numeric"
          />
        )}

        <Button type="submit" className="w-full" loading={isLoading}>
          {otpSent ? "Verify & Sign in" : "Send code"}
        </Button>

        {otpSent && (
          <button
            type="button"
            onClick={handleSendOtp}
            disabled={otpCooldown > 0 || isLoading}
            className="w-full text-center text-xs text-muted hover:text-foreground transition-colors disabled:opacity-50"
          >
            {otpCooldown > 0 ? `Resend code in ${otpCooldown}s` : "Resend code"}
          </button>
        )}

        <p className="text-center text-sm text-muted">
          <button
            type="button"
            onClick={switchToPassword}
            className="text-primary hover:underline font-medium"
          >
            Use password instead
          </button>
        </p>

        <p className="text-center text-sm text-muted">
          Don't have an account?{" "}
          <button
            type="button"
            onClick={onSwitchToSignup}
            className="text-primary hover:underline font-medium"
          >
            Sign up
          </button>
        </p>
      </form>
      {deviceBlockedModal}
      </>
    );
  }

  return (
    <>
    <form onSubmit={handlePasswordSubmit} className="space-y-4">

      <Input
        type="email"
        label="Email"
        placeholder="you@example.com"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        required
        autoComplete="email"
      />

      <div>
        <div className="w-full">
          <label className="block text-sm font-medium text-foreground mb-1.5">
            Password
          </label>
          <div className="relative">
            <input
              type={showPassword ? "text" : "password"}
              className="w-full px-4 py-3 pr-10 rounded-xl bg-surface-2 border border-border text-foreground placeholder:text-muted focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary transition-all duration-200"
              placeholder="Enter your password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              autoComplete="current-password"
            />
            <button
              type="button"
              tabIndex={-1}
              onClick={() => setShowPassword((p) => !p)}
              aria-label={showPassword ? "Hide password" : "Show password"}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-muted hover:text-foreground transition-colors"
            >
              {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
            </button>
          </div>
        </div>
        <div className="mt-1.5 text-right">
          <Link
            to="/forgot-password"
            className="text-xs text-muted hover:text-foreground transition-colors"
          >
            Forgot password?
          </Link>
        </div>
      </div>

      <Button type="submit" className="w-full" loading={isLoading}>
        Sign In
      </Button>

      <p className="text-center text-sm text-muted">
        <button
          type="button"
          onClick={switchToOtp}
          className="text-primary hover:underline font-medium"
        >
          Use a one-time code instead
        </button>
      </p>

      <p className="text-center text-sm text-muted">
        Don't have an account?{" "}
        <button
          type="button"
          onClick={onSwitchToSignup}
          className="text-primary hover:underline font-medium"
        >
          Sign up
        </button>
      </p>
    </form>
    {deviceBlockedModal}
    </>
  );
}
