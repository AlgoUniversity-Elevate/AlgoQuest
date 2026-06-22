import { useNavigate, Link } from "react-router";
import { SignupForm } from "~/components/auth";
import { useAuth } from "~/lib/auth";
import { useEffect } from "react";

export function meta() {
  return [
    { title: "Sign Up - AlgoUniversity" },
    { name: "description", content: "Create your AlgoUniversity account." },
  ];
}

export default function SignUp() {
  const navigate = useNavigate();
  const { isAuthenticated, isLoading } = useAuth();

  useEffect(() => {
    if (!isLoading && isAuthenticated) {
      navigate("/dashboard", { replace: true });
    }
  }, [isAuthenticated, isLoading, navigate]);

  return (
    <div className="min-h-screen bg-[#0a0a0a] flex items-center justify-center px-4">
      <div className="w-full max-w-md">
        <div className="mb-5 text-center">
          <Link to="/">
            <img src="/AlgoU_yc_white.png" alt="AlgoUniversity" className="h-16 mx-auto mb-2 mt-2" />
          </Link>
          <h1 className="text-2xl font-bold text-white mb-1">Create your account</h1>
          <p className="text-sm text-gray-400">Join 20,000+ engineers leveling up their careers.</p>
        </div>

        <div className="bg-[#1a1a1a] border border-gray-800 rounded-2xl p-8">
          <SignupForm
            onSuccess={() => navigate("/dashboard")}
            onSwitchToLogin={() => navigate("/signin")}
          />
        </div>

        <p className="mt-4 mb-2 text-center text-sm text-gray-500">
          <Link to="/" className="text-gray-400 hover:text-gray-200 transition-colors">
            &larr; Back to home
          </Link>
        </p>
      </div>
    </div>
  );
}
