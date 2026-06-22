import { useNavigate, useSearchParams, Link } from "react-router";
import { LoginForm } from "~/components/auth";
import { useAuth } from "~/lib/auth";
import { useEffect } from "react";

export function meta() {
  return [
    { title: "Sign In - AlgoUniversity" },
    { name: "description", content: "Sign in to your AlgoUniversity account." },
  ];
}

export default function SignIn() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { isAuthenticated, isLoading } = useAuth();

  const redirectTo = searchParams.get("redirect") || "/dashboard";

  useEffect(() => {
    if (!isLoading && isAuthenticated) {
      navigate(redirectTo, { replace: true });
    }
  }, [isAuthenticated, isLoading, navigate, redirectTo]);

  return (
    <div className="min-h-screen bg-[#0a0a0a] flex items-center justify-center px-4">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <Link to="/">
            <img src="/AlgoU_yc_white.png" alt="AlgoUniversity" className="h-16 mx-auto mb-6" />
          </Link>
          <h1 className="text-2xl font-bold text-white mb-2">Welcome back</h1>
          <p className="text-sm text-gray-400">Sign in to continue your learning journey.</p>
        </div>

        <div className="bg-[#1a1a1a] border border-gray-800 rounded-2xl p-8">
          <LoginForm
            onSuccess={() => navigate(redirectTo, { replace: true })}
            onSwitchToSignup={() => navigate("/signup")}
          />
        </div>

        <p className="mt-6 text-center text-sm text-gray-500">
          <Link to="/" className="text-gray-400 hover:text-gray-200 transition-colors">
            &larr; Back to home
          </Link>
        </p>
      </div>
    </div>
  );
}
