// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useState, useEffect } from "react";
import { Link, useLocation } from "react-router";
import { Sun, Moon, Menu, X, LogIn, LayoutDashboard, Layers, Settings, LogOut, User } from "lucide-react";
import { useTheme } from "~/lib/theme";
import { useAuth } from "~/lib/auth";
import { UserMenu } from "~/components/auth/UserMenu";
import { NotificationBell } from "~/components/notifications";
import { GlobalSearch } from "~/components/GlobalSearch";
import { cn } from "~/lib/utils";
import { BrandLogo } from "~/components/ui/BrandLogo";

const NAV_LINKS = [
  { label: "Programs", href: "#programs" },
  { label: "How it works", href: "#how-it-works" },
  { label: "Learning model", href: "#learning-model" },
  { label: "FAQ", href: "#faq" },
];

export function Navbar() {
  const [scrolled, setScrolled] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const { colorMode, toggleColorMode } = useTheme();
  const { user, isAuthenticated, isLoading, logout } = useAuth();
  const { pathname } = useLocation();

  const isDark = colorMode === "dark";

  useEffect(() => {
    const handler = () => setScrolled(window.scrollY > 12);
    window.addEventListener("scroll", handler, { passive: true });
    handler();
    return () => window.removeEventListener("scroll", handler);
  }, []);

  const handleMobileLogout = async () => {
    setMobileOpen(false);
    await logout();
  };

  return (
    <header
      className={cn(
        "sticky top-0 z-50 w-full transition-all duration-300",
        scrolled
          ? "bg-background/95 backdrop-blur-md border-b border-border shadow-md shadow-black/5 dark:shadow-black/40"
          : "bg-background border-b border-border"
      )}
      aria-label="Main navigation"
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-14 md:h-16 gap-4">
          
          {/* ── Left: AlgoQuest mark + divider + AlgoUniversity logo image ONLY ── */}
          <div className="flex items-center gap-2.5 sm:gap-3 flex-shrink-0">
            <Link
              to="/"
              className="flex items-center gap-2 focus:outline-none focus-visible:ring-2 focus-visible:ring-primary rounded"
              aria-label="AlgoQuest home"
            >
            </Link>

            <Link
              to="/"
              className="flex items-center focus:outline-none focus-visible:ring-2 focus-visible:ring-primary rounded"
              aria-label="AlgoUniversity"
            >
              <BrandLogo size="nav" />
            </Link>
          </div>

          {/* ── Center: Limited Seats indicator ── */}
          <div className="hidden sm:flex items-center gap-2 text-xs sm:text-sm font-medium px-3 py-1 rounded-full bg-primary/5 border border-primary/15">
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75" />
              <span className="relative inline-flex rounded-full h-2 w-2 bg-red-500" />
            </span>
            <span className="text-red-500 font-medium">Limited Seats Available —</span>
            <span className="text-red-500 font-bold">Enroll Now</span>
          </div>

          {/* ── Right: Search + Theme toggle + Authentication State (Log in / UserMenu) ── */}
          <div className="flex items-center gap-2 sm:gap-2.5">
            
            {/* Global Search button (Cmd+K / Modal) */}
            <GlobalSearch />

            {/* Light / Dark Theme Toggle */}
            <button
              type="button"
              onClick={toggleColorMode}
              className="p-2 text-muted hover:text-foreground hover:bg-surface-2 rounded-xl transition-colors duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
              aria-label={isDark ? "Switch to light theme" : "Switch to dark theme"}
              title={isDark ? "Switch to light theme" : "Switch to dark theme"}
            >
              {isDark ? (
                <Sun className="w-4 h-4 text-amber-400 hover:text-amber-300 transition-colors" />
              ) : (
                <Moon className="w-4 h-4 text-zinc-700 hover:text-zinc-900 transition-colors" />
              )}
            </button>

            {/* Dynamic Authentication Control: UserMenu or Log in button */}
            {isLoading ? (
              <div className="w-20 h-9 rounded-xl bg-surface-2 animate-pulse" />
            ) : isAuthenticated && user ? (
              <>
                <NotificationBell />
                <UserMenu />
              </>
            ) : (
              <Link
                to="/signin"
                className={cn(
                  "inline-flex items-center gap-2 px-3.5 py-1.5 sm:py-2 rounded-xl text-sm font-semibold",
                  "bg-surface-2 hover:bg-surface-3 border border-border text-foreground",
                  "transition-colors duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-primary shadow-sm"
                )}
              >
                <LogIn className="w-4 h-4 text-muted" />
                <span>Log in</span>
              </Link>
            )}

            {/* Mobile menu toggle */}
            <button
              type="button"
              className="md:hidden text-muted hover:text-foreground p-1.5 rounded-lg focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
              onClick={() => setMobileOpen((o) => !o)}
              aria-label={mobileOpen ? "Close menu" : "Open menu"}
              aria-expanded={mobileOpen}
            >
              {mobileOpen ? <X size={20} /> : <Menu size={20} />}
            </button>
          </div>

        </div>
      </div>

      {/* Mobile Menu */}
      {mobileOpen && (
        <div className="md:hidden bg-background border-t border-border px-4 py-4 space-y-3">
          <div className="sm:hidden flex items-center gap-2 text-xs font-medium py-2 px-3 rounded-lg bg-primary/5 border border-primary/15 mb-2">
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75" />
              <span className="relative inline-flex rounded-full h-2 w-2 bg-red-500" />
            </span>
            <span className="text-red-500 font-medium">Limited Seats Available —</span>
            <span className="text-red-500 font-bold">Enroll Now</span>
          </div>

          {/* User info on mobile if authenticated */}
          {isAuthenticated && user && (
            <div className="p-3 bg-surface-2 border border-border rounded-xl mb-3">
              <div className="flex items-center gap-2.5">
                {user.avatar ? (
                  <img
                    src={user.avatar}
                    alt={user.name}
                    className="w-8 h-8 rounded-full object-cover"
                  />
                ) : (
                  <div className="w-8 h-8 rounded-full bg-primary/20 flex items-center justify-center flex-shrink-0">
                    <User className="w-4 h-4 text-primary" />
                  </div>
                )}
                <div className="min-w-0">
                  <p className="text-sm font-bold text-foreground truncate">{user.name}</p>
                  <p className="text-xs text-muted truncate">{user.email}</p>
                </div>
              </div>
              <div className="mt-3 pt-2 border-t border-border grid grid-cols-3 gap-2 text-center text-xs">
                {pathname !== "/dashboard" && (
                  <Link
                    to="/dashboard"
                    onClick={() => setMobileOpen(false)}
                    className="py-1.5 px-2 bg-surface-1 rounded-lg text-foreground hover:bg-surface-3 transition-colors"
                  >
                    Dashboard
                  </Link>
                )}
                <Link
                  to="/showcase"
                  onClick={() => setMobileOpen(false)}
                  className="py-1.5 px-2 bg-surface-1 rounded-lg text-foreground hover:bg-surface-3 transition-colors"
                >
                  Showcase
                </Link>
                <Link
                  to="/ctf"
                  onClick={() => setMobileOpen(false)}
                  className="py-1.5 px-2 bg-surface-1 rounded-lg text-foreground hover:bg-surface-3 transition-colors"
                >
                  CTF Arena
                </Link>
                <Link
                  to="/profile"
                  onClick={() => setMobileOpen(false)}
                  className="py-1.5 px-2 bg-surface-1 rounded-lg text-foreground hover:bg-surface-3 transition-colors"
                >
                  Profile
                </Link>
              </div>
            </div>
          )}

          {NAV_LINKS.map((link) => (
            <a
              key={link.label}
              href={link.href}
              className="block text-sm text-muted hover:text-foreground transition-colors py-1.5"
              onClick={() => setMobileOpen(false)}
            >
              {link.label}
            </a>
          ))}

          <div className="pt-2 border-t border-border space-y-2">
            {!isAuthenticated ? (
              <Link
                to="/signin"
                className="inline-flex items-center justify-center gap-2 bg-surface-2 hover:bg-surface-3 border border-border text-foreground text-sm font-semibold px-4 py-2.5 rounded-lg transition-colors w-full"
                onClick={() => setMobileOpen(false)}
              >
                <LogIn className="w-4 h-4 text-muted" />
                <span>Log in</span>
              </Link>
            ) : (
              <button
                type="button"
                onClick={handleMobileLogout}
                className="inline-flex items-center justify-center gap-2 bg-surface-2 hover:bg-surface-3 border border-border text-foreground text-sm font-semibold px-4 py-2.5 rounded-lg transition-colors w-full"
              >
                <LogOut className="w-4 h-4 text-muted" />
                <span>Sign out</span>
              </button>
            )}

          </div>
        </div>
      )}
    </header>
  );
}

