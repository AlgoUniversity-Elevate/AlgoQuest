import { useState, type FormEvent } from "react";
import { Link } from "react-router";
import { api } from "~/lib/api";
import { useToast } from "~/lib/toast";

export function meta() {
  return [
    { title: "Forgot Password - AlgoElevate" },
    { name: "description", content: "Reset your AlgoElevate password." },
  ];
}

export default function ForgotPassword() {
  const toast = useToast();
  const [email, setEmail] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    try {
      await api.forgotPassword(email);
    } catch {
      // Intentionally swallow — always show the safe message
    } finally {
      setIsLoading(false);
      setSubmitted(true);
      toast.success("Reset link sent! Check your inbox.");
    }
  };

  return (
    <div className="min-h-screen bg-[#0a0a0a] flex items-center justify-center px-4">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <Link to="/">
            <img src="/AlgoU_yc_white.png" alt="AlgoElevate" className="h-9 mx-auto mb-6" />
          </Link>
          <h1 className="text-2xl font-bold text-white mb-2">Forgot your password?</h1>
          <p className="text-sm text-gray-400">
            Enter your email and we'll send you a reset link.
          </p>
        </div>

        <div className="bg-[#1a1a1a] border border-gray-800 rounded-2xl p-8">
          {submitted ? (
            <p className="text-sm text-gray-300 text-center leading-relaxed">
              If an account exists for that email, you'll receive a reset link shortly.
              Check your inbox (and spam folder).
            </p>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="space-y-1.5">
                <label className="block text-sm font-medium text-gray-300">
                  Email address
                </label>
                <input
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
                {isLoading ? "Sending…" : "Send Reset Link"}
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
