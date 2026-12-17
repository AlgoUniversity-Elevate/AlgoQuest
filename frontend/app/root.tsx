// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useEffect } from "react";
import {
  isRouteErrorResponse,
  Links,
  Link,
  Meta,
  Outlet,
  Scripts,
  ScrollRestoration,
} from "react-router";

import type { Route } from "./+types/root";
import "./app.css";
import { ThemeProvider } from "~/lib/theme";
import { AuthProvider } from "~/lib/auth";
import { AnalyticsProvider } from "~/components/AnalyticsProvider";
import { captureError } from "~/lib/analytics";
import { ToastProvider } from "~/lib/toast";
import { MotionProvider } from "~/components/animations";
import { Toaster } from "~/components/ui";

export const links: Route.LinksFunction = () => [
  { rel: "preconnect", href: "https://fonts.googleapis.com" },
  {
    rel: "preconnect",
    href: "https://fonts.gstatic.com",
    crossOrigin: "anonymous",
  },
  {
    rel: "stylesheet",
    href: "https://fonts.googleapis.com/css2?family=Inter:ital,opsz,wght@0,14..32,100..900;1,14..32,100..900&family=Playfair+Display:ital,wght@0,400..900;1,400..900&display=swap",
  },
  // Favicon links
  { rel: "icon", type: "image/png", sizes: "16x16", href: "/favicon-16x16.png" },
  { rel: "icon", type: "image/png", sizes: "32x32", href: "/favicon-32x32.png" },
  { rel: "apple-touch-icon", sizes: "180x180", href: "/apple-touch-icon.png" },
  { rel: "manifest", href: "/site.webmanifest" },
];

export const meta: Route.MetaFunction = () => [
  { name: "theme-color", content: "#ef4444" },
  { property: "og:site_name", content: "AlgoUniversity" },
  { property: "og:type", content: "website" },
  { name: "twitter:card", content: "summary_large_image" },
];

export function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" data-theme="red-500" data-color-mode="dark">
      <head>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <Meta />
        <Links />
        {/* Restore persisted theme/color-mode before first paint to prevent flash */}
        <script dangerouslySetInnerHTML={{ __html: `
          try {
            var t = localStorage.getItem('algoquest-theme');
            var m = localStorage.getItem('algoquest-color-mode');
            if (t) document.documentElement.setAttribute('data-theme', t);
            if (m) document.documentElement.setAttribute('data-color-mode', m);
          } catch(e) {}
        `}} />
      </head>
      <body>
        <a
          href="#main-content"
          className="sr-only focus:not-sr-only focus:fixed focus:top-4 focus:left-4 focus:z-[200] focus:px-4 focus:py-2 focus:rounded-lg focus:bg-primary focus:text-primary-foreground focus:font-semibold focus:shadow-lg focus:outline-none focus:ring-2 focus:ring-white"
        >
          Skip to main content
        </a>
        <ThemeProvider>
          <AuthProvider>
            <AnalyticsProvider>
              <ToastProvider>
                <MotionProvider>
                  {children}
                </MotionProvider>
                <Toaster />
              </ToastProvider>
            </AnalyticsProvider>
          </AuthProvider>
        </ThemeProvider>
        <ScrollRestoration />
        <Scripts />
      </body>
    </html>
  );
}

export default function App() {
  return <Outlet />;
}

export function ErrorBoundary({ error }: Route.ErrorBoundaryProps) {
  let message = "Oops!";
  let details = "An unexpected error occurred.";
  let stack: string | undefined;

  useEffect(() => {
    captureError(error, { source: "route_error_boundary" });
  }, [error]);

  if (isRouteErrorResponse(error)) {
    message = error.status === 404 ? "404" : "Error";
    details =
      error.status === 404
        ? "The requested page could not be found."
        : error.statusText || details;
  } else if (import.meta.env.DEV && error && error instanceof Error) {
    details = error.message;
    stack = error.stack;
  }

  return (
    <main className="min-h-screen bg-background flex flex-col items-center justify-center p-4 text-center">
      <h1 className="text-6xl font-bold text-primary mb-4">{message}</h1>
      <p className="text-muted text-lg mb-8 max-w-md">{details}</p>
      <div className="flex flex-col sm:flex-row gap-3">
        <Link
          to="/"
          className="px-6 py-3 rounded-xl bg-primary text-white font-semibold hover:bg-primary/90 transition-colors"
        >
          Go to Home
        </Link>
        <Link
          to="/signin"
          className="px-6 py-3 rounded-xl border border-border text-foreground font-semibold hover:bg-surface-2 transition-colors"
        >
          Sign In
        </Link>
      </div>
      {stack && (
        <pre className="w-full max-w-2xl p-4 overflow-x-auto bg-surface-1 rounded-lg mt-8 text-left">
          <code className="text-sm">{stack}</code>
        </pre>
      )}
    </main>
  );
}
