// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router";
import { api } from "~/lib/api";
import { useToast } from "~/lib/toast";
import { BrandLogo } from "~/components/ui/BrandLogo";

const OTP_RESEND_COOLDOWN = 60;
const PWD_RESET_TOKEN_KEY = "pwd_reset_token";

export function meta() {
  return [
    { title: "Forgot Password - AlgoUniversity" },
    { name: "description", content: "Reset your AlgoUniversity password." },
  ];
}

export default function ForgotPassword() {
  const toast = useToast();
  const navigate = useNavigate();

  const [step, setStep] = useState<"email" | "otp">("email");
  const [email, setEmail] = useState("");
  const [otp, setOtp] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");
  const [cooldown, setCooldown] = useState(0);

  useEffect(() => {
    if (cooldown <= 0) return;
    const t = setInterval(() => setCooldown((s) => Math.max(0, s - 1)), 1000);
    return () => clearInterval(t);
  }, [cooldown]);

  const handleSendCode = async (e: FormEvent) => {
    e.preventDefault();
    if (cooldown > 0) return;
    setError("");
    setIsLoading(true);
    try {
      await api.requestPasswordResetOtp(email.trim().toLowerCase());
      toast.success("If an account exists with that email, a reset code has been sent.");
      setStep("otp");
      setCooldown(OTP_RESEND_COOLDOWN);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleResend = async () => {
    if (cooldown > 0 || isLoading) return;
    setError("");
    setIsLoading(true);
    try {
      await api.requestPasswordResetOtp(email.trim().toLowerCase());
      toast.success("A new reset code has been sent.");
      setCooldown(OTP_RESEND_COOLDOWN);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Couldn't resend code. Try again.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleVerifyOtp = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    setIsLoading(true);
    try {
      const { reset_token } = await api.verifyPasswordResetOtp(email.trim().toLowerCase(), otp.trim());
      sessionStorage.setItem(PWD_RESET_TOKEN_KEY, reset_token);
      navigate("/reset-password");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invalid or expired code.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0a0a0a] flex items-center justify-center px-4">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <Link to="/">
            <BrandLogo size="auth" surface="dark" className="mx-auto mb-4" />
          </Link>
          <h1 className="text-2xl font-bold text-white mb-2">
            {step === "email" ? "Forgot your password?" : "Check your email"}
          </h1>
          <p className="text-sm text-gray-400">
            {step === "email"
              ? "Enter your email and we'll send you a reset code."
              : `We sent a 6-digit code to ${email}. Enter it below.`}
          </p>
        </div>

        <div className="bg-[#1a1a1a] border border-gray-800 rounded-2xl p-8">
          {error && (
            <div className="mb-4 p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-sm">
              {error}
            </div>
          )}

          {step === "email" ? (
            <form onSubmit={handleSendCode} className="space-y-4">
              <div className="space-y-1.5">
                <label htmlFor="forgot-email" className="block text-sm font-medium text-gray-300">Email address</label>
                <input
                  id="forgot-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  autoComplete="email"
                  className="w-full px-4 py-2.5 rounded-lg bg-[#0f0f0f] border border-gray-700
                             text-white placeholder-gray-600 text-sm
                             focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                />
              </div>
              <button
                type="submit"
                disabled={isLoading}
                className="w-full py-2.5 px-4 rounded-lg bg-primary text-primary-foreground hover:bg-primary-hover active:scale-[0.98]
                           disabled:opacity-60 disabled:cursor-not-allowed
                           text-white text-sm font-semibold transition-colors"
              >
                {isLoading ? "Sending…" : "Send Reset Code"}
              </button>
            </form>
          ) : (
            <form onSubmit={handleVerifyOtp} className="space-y-4">
              <div className="space-y-1.5">
                <label htmlFor="forgot-otp" className="block text-sm font-medium text-gray-300">6-digit code</label>
                <input
                  id="forgot-otp"
                  type="text"
                  required
                  value={otp}
                  onChange={(e) => setOtp(e.target.value.replace(/\D/g, "").slice(0, 6))}
                  placeholder="000000"
                  autoComplete="one-time-code"
                  inputMode="numeric"
                  maxLength={6}
                  className="w-full px-4 py-2.5 rounded-lg bg-[#0f0f0f] border border-gray-700
                             text-white placeholder-gray-600 text-sm tracking-widest text-center
                             focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                />
              </div>
              <button
                type="submit"
                disabled={isLoading || otp.length < 6}
                className="w-full py-2.5 px-4 rounded-lg bg-primary text-primary-foreground hover:bg-primary-hover active:scale-[0.98]
                           disabled:opacity-60 disabled:cursor-not-allowed
                           text-white text-sm font-semibold transition-colors"
              >
                {isLoading ? "Verifying…" : "Verify Code"}
              </button>
              <button
                type="button"
                onClick={handleResend}
                disabled={cooldown > 0 || isLoading}
                className="w-full text-center text-xs text-gray-500 hover:text-gray-300 transition-colors disabled:opacity-50"
              >
                {cooldown > 0 ? `Resend code in ${cooldown}s` : "Resend code"}
              </button>
              <button
                type="button"
                onClick={() => { setStep("email"); setOtp(""); setError(""); }}
                className="w-full text-center text-xs text-gray-500 hover:text-gray-300 transition-colors"
              >
                &larr; Change email
              </button>
            </form>
          )}
        </div>

        <p className="mt-6 text-center text-sm text-gray-500">
          <Link to="/" className="text-gray-400 hover:text-gray-200 transition-colors">
            &larr; Back to login
          </Link>
        </p>
      </div>
    </div>
  );
}
