// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useNavigate, useSearchParams, Link } from "react-router";
import { LoginForm } from "~/components/auth";
import { useAuth } from "~/lib/auth";
import { useEffect } from "react";
import { BrandLogo } from "~/components/ui/BrandLogo";

export function meta() {
  return [
    { title: "Sign In - AlgoUniversity" },
    { name: "description", content: "Sign in to your AlgoUniversity account." },
  ];
}

export function getSafeRedirect(redirect: string | null): string {
  if (
    !redirect ||
    !redirect.startsWith("/") ||
    redirect.startsWith("//") ||
    redirect.includes("://") ||
    redirect.includes("\\")
  ) {
    return "/dashboard";
  }

  return redirect;
}

export default function SignIn() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { isAuthenticated, isLoading } = useAuth();

  const redirectTo = getSafeRedirect(searchParams.get("redirect"));

  useEffect(() => {
    if (!isLoading && isAuthenticated) {
      navigate(redirectTo, { replace: true });
    }
  }, [isAuthenticated, isLoading, navigate, redirectTo]);

  return (
    <div className="min-h-screen bg-background flex items-center justify-center px-4">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <Link to="/" className="inline-block mb-6">
            <BrandLogo size="auth" className="mx-auto" />
          </Link>
          <h1 className="text-2xl font-bold text-foreground mb-2">Welcome back</h1>
          <p className="text-sm text-muted">Sign in to continue your learning journey.</p>
        </div>

        <div className="bg-surface-1 border border-border rounded-2xl p-8">
          <LoginForm
            onSuccess={() => navigate(redirectTo, { replace: true })}
            onSwitchToSignup={() => navigate("/signup")}
          />
        </div>

        <p className="mt-6 text-center text-sm text-muted">
          <Link to="/" className="text-muted hover:text-foreground transition-colors">
            &larr; Back to home
          </Link>
        </p>
      </div>
    </div>
  );
}
