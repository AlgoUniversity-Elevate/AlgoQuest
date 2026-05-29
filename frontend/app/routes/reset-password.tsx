import { useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router";
import { api } from "~/lib/api";

export function meta() {
  return [
    { title: "Reset Password | AlgoUniversity" },
    { name: "description", content: "Set a new password for your AlgoUniversity account." },
  ];
}

export default function ResetPassword() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") ?? "";
  const navigate = useNavigate();

  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [clientError, setClientError] = useState("");
  const [apiError, setApiError] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [success, setSuccess] = useState(false);

  if (!token) {
    return (
      <div className="min-h-screen bg-[#0a0a0a] flex items-center justify-center px-4">
        <div className="text-center">
          <p className="text-gray-300 mb-4">Invalid reset link.</p>
          <Link to="/forgot-password" className="text-indigo-400 hover:text-indigo-300 text-sm transition-colors">
            Request a new one
          </Link>
        </div>
      </div>
    );
  }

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
      await api.resetPassword(token, password);
      setSuccess(true);
      setTimeout(() => navigate("/"), 2000);
    } catch (err) {
      setApiError(err instanceof Error ? err.message : "Something went wrong. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0a0a0a] flex items-center justify-center px-4">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <Link to="/">
            <img src="/AlgoU_yc_white.png" alt="AlgoElevate" className="h-9 mx-auto mb-6" />
          </Link>
          <h1 className="text-2xl font-bold text-white mb-2">Set a new password</h1>
          <p className="text-sm text-gray-400">Choose a strong password for your account.</p>
        </div>

        <div className="bg-[#1a1a1a] border border-gray-800 rounded-2xl p-8">
          {success ? (
            <p className="text-sm text-green-400 text-center leading-relaxed">
              Password reset successfully! Redirecting to login…
            </p>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              {(clientError || apiError) && (
                <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-sm">
                  {clientError || apiError}
                </div>
              )}

              <div className="space-y-1.5">
                <label className="block text-sm font-medium text-gray-300">New password</label>
                <input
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
                <label className="block text-sm font-medium text-gray-300">Confirm password</label>
                <input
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
                {isLoading ? "Resetting…" : "Reset Password"}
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
