// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useState, useEffect, type FormEvent } from "react";
import { Link, useNavigate } from "react-router";
import { api } from "~/lib/api";
import { useToast } from "~/lib/toast";
import { BrandLogo } from "~/components/ui/BrandLogo";

const PWD_RESET_TOKEN_KEY = "pwd_reset_token";

export function meta() {
  return [
    { title: "Set New Password - AlgoUniversity" },
    { name: "description", content: "Set a new password for your AlgoUniversity account." },
  ];
}

export default function ResetPassword() {
  const navigate = useNavigate();
  const toast = useToast();

  const [resetToken, setResetToken] = useState<string | null>(null);
  const [tokenChecked, setTokenChecked] = useState(false);
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [clientError, setClientError] = useState("");
  const [apiError, setApiError] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    const token = sessionStorage.getItem(PWD_RESET_TOKEN_KEY);
    setResetToken(token);
    setTokenChecked(true);
  }, []);

  const handleSkip = () => {
    sessionStorage.removeItem(PWD_RESET_TOKEN_KEY);
    navigate("/");
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setClientError("");
    setApiError("");

    if (password.length < 6) {
      setClientError("Password must be at least 6 characters.");
      return;
    }
    if (password !== confirmPassword) {
      setClientError("Passwords do not match.");
      return;
    }

    setIsLoading(true);
    try {
      await api.setNewPassword(resetToken!, password, confirmPassword);
      sessionStorage.removeItem(PWD_RESET_TOKEN_KEY);
      toast.success("Password changed! Please log in with your new password.");
      navigate("/");
    } catch (err) {
      setApiError(err instanceof Error ? err.message : "Something went wrong. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  if (!tokenChecked) {
    return null;
  }

  if (!resetToken) {
    return (
      <div className="min-h-screen bg-[#0a0a0a] flex items-center justify-center px-4">
        <div className="text-center">
          <p className="text-gray-300 mb-4">Your reset session has expired or is invalid.</p>
          <Link
            to="/forgot-password"
            className="text-indigo-400 hover:text-indigo-300 text-sm transition-colors"
          >
            Request a new reset code
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#0a0a0a] flex items-center justify-center px-4">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <Link to="/">
            <BrandLogo size="auth" surface="dark" className="mx-auto mb-6" />
          </Link>
          <h1 className="text-2xl font-bold text-white mb-2">Set a new password</h1>
          <p className="text-sm text-gray-400">Choose a strong password for your account.</p>
        </div>

        <div className="bg-[#1a1a1a] border border-gray-800 rounded-2xl p-8">
          <form onSubmit={handleSubmit} className="space-y-4">
            {(clientError || apiError) && (
              <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-sm">
                {clientError || apiError}
              </div>
            )}

            <div className="space-y-1.5">
              <label htmlFor="reset-password" className="block text-sm font-medium text-gray-300">New password</label>
              <input
                id="reset-password"
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="At least 6 characters"
                autoComplete="new-password"
                className="w-full px-4 py-2.5 rounded-lg bg-[#0f0f0f] border border-gray-700
                           text-white placeholder-gray-600 text-sm
                           focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
              />
            </div>

            <div className="space-y-1.5">
              <label htmlFor="reset-confirm-password" className="block text-sm font-medium text-gray-300">Confirm password</label>
              <input
                id="reset-confirm-password"
                type="password"
                required
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Repeat your new password"
                autoComplete="new-password"
                className="w-full px-4 py-2.5 rounded-lg bg-[#0f0f0f] border border-gray-700
                           text-white placeholder-gray-600 text-sm
                           focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
              />
            </div>

            <button
              type="submit"
              disabled={isLoading}
              className="w-full py-2.5 px-4 rounded-lg bg-indigo-600 hover:bg-indigo-500
                         disabled:opacity-60 disabled:cursor-not-allowed
                         text-white text-sm font-semibold transition-colors"
            >
              {isLoading ? "Saving…" : "Set New Password"}
            </button>

            <button
              type="button"
              onClick={handleSkip}
              className="w-full text-center text-xs text-gray-500 hover:text-gray-300 transition-colors"
            >
              Skip for now (you'll need to reset again to log in)
            </button>
          </form>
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
