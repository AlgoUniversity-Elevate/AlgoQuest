import { useNavigate, Link } from "react-router";
import { SignupForm } from "~/components/auth";
import { useAuth } from "~/lib/auth";
import { useTheme } from "~/lib/theme";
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
  const { colorMode } = useTheme();
  const logoSrc = colorMode === "dark" ? "/AlgoU_yc_white.png" : "/AlgoU_yc_black.png";

  useEffect(() => {
    if (!isLoading && isAuthenticated) {
      navigate("/dashboard", { replace: true });
    }
  }, [isAuthenticated, isLoading, navigate]);

  return (
    <div className="min-h-screen bg-background flex items-center justify-center px-4">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <Link to="/" className="inline-block mb-6">
            <img src={logoSrc} alt="AlgoUniversity" className="h-9 mx-auto" />
          </Link>
          <h1 className="text-2xl font-bold text-foreground mb-2">Create your account</h1>
          <p className="text-sm text-muted">Join 20,000+ engineers leveling up their careers.</p>
        </div>

        <div className="bg-surface-1 border border-border rounded-2xl p-8">
          <SignupForm
            onSuccess={() => navigate("/dashboard")}
            onSwitchToLogin={() => navigate("/signin")}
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
