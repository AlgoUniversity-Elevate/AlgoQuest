// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useState, useEffect, type FormEvent } from "react";
import { Link, useNavigate } from "react-router";
import { Eye, EyeOff } from "lucide-react";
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
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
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
      <div className="min-h-screen bg-background flex items-center justify-center px-4">
        <div className="text-center">
          <p className="text-foreground mb-4">Your reset session has expired or is invalid.</p>
          <Link
            to="/forgot-password"
            className="text-primary hover:text-primary-hover text-sm transition-colors"
          >
            Request a new reset code
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background flex items-center justify-center px-4">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <Link to="/">
            <BrandLogo size="auth" className="mx-auto mb-6" />
          </Link>
          <h1 className="text-2xl font-bold text-foreground mb-2">Set a new password</h1>
          <p className="text-sm text-muted">Choose a strong password for your account.</p>
        </div>

        <div className="bg-surface-1 border border-border rounded-2xl p-8">
          <form onSubmit={handleSubmit} className="space-y-4">
            {(clientError || apiError) && (
              <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-700 dark:text-red-400 text-sm">
                {clientError || apiError}
              </div>
            )}

            <div className="space-y-1.5">
              <label htmlFor="new-password" className="block text-sm font-medium text-foreground">
                New password
              </label>
              <div className="relative">
                <input
                  id="new-password"
                  type={showPassword ? "text" : "password"}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="At least 6 characters"
                  autoComplete="new-password"
                  className="w-full px-4 py-2.5 pr-10 rounded-lg bg-surface-2 border border-border
                             text-foreground placeholder:text-muted text-sm
                             focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary transition-colors"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((visible) => !visible)}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-muted hover:text-foreground transition-colors"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <div className="space-y-1.5">
              <label htmlFor="confirm-password" className="block text-sm font-medium text-foreground">
                Confirm password
              </label>
              <div className="relative">
                <input
                  id="confirm-password"
                  type={showConfirmPassword ? "text" : "password"}
                  required
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="Repeat your new password"
                  autoComplete="new-password"
                  className="w-full px-4 py-2.5 pr-10 rounded-lg bg-surface-2 border border-border
                             text-foreground placeholder:text-muted text-sm
                             focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary transition-colors"
                />
                <button
                  type="button"
                  onClick={() => setShowConfirmPassword((visible) => !visible)}
                  aria-label={showConfirmPassword ? "Hide password" : "Show password"}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-muted hover:text-foreground transition-colors"
                >
                  {showConfirmPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={isLoading}
              className="w-full py-2.5 px-4 rounded-lg bg-primary text-primary-foreground hover:bg-primary-hover
                         disabled:opacity-60 disabled:cursor-not-allowed
                         text-sm font-semibold transition-colors"
            >
              {isLoading ? "Saving…" : "Set New Password"}
            </button>

            <button
              type="button"
              onClick={handleSkip}
              className="w-full text-center text-xs text-muted hover:text-foreground transition-colors"
            >
              Skip for now (you'll need to reset again to log in)
            </button>
          </form>
        </div>

        <p className="mt-6 text-center text-sm text-muted">
          <Link to="/" className="text-muted hover:text-foreground transition-colors">
            &larr; Back to login
          </Link>
        </p>
      </div>
    </div>
  );
}
