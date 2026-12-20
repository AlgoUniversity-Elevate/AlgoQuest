// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useState, useEffect, type ReactNode } from "react";
import { Link, useLocation } from "react-router";
import { Sun, Moon, Menu, X, LogIn, LogOut, User } from "lucide-react";
import { useTheme } from "~/lib/theme";
import { useAuth } from "~/lib/auth";
import { UserMenu } from "~/components/auth/UserMenu";
import { GlobalSearch } from "~/components/GlobalSearch";
import { cn } from "~/lib/utils";
import { BrandLogo } from "~/components/ui/BrandLogo";

export interface NavLinkItem {
  label: string;
  href: string;
}

const DEFAULT_MOBILE_LINKS: NavLinkItem[] = [
  { label: "Home", href: "/" },
  { label: "Showcase", href: "/showcase" },
  { label: "CTF Arena", href: "/ctf" },
  { label: "FAQ", href: "/faq" },
];

export interface NavbarProps {
  /** Optional left mobile sidebar toggle (e.g., Curriculum or Knowledge Base drawer) */
  menuToggle?: ReactNode;
  /** Optional context label shown beside the logo on sm+ screens (e.g., cohort name) */
  contextLabel?: string;
  /** Optional cohort slug to scope GlobalSearch */
  cohortSlug?: string;
  /** Show the landing-page Limited Seats indicator pill */
  showPromoBanner?: boolean;
  /** Optional mobile navigation links (defaults to primary site routes) */
  navLinks?: NavLinkItem[];
  /** Optional custom handler for Log in button (e.g., opening an in-page AuthModal) */
  onSignInClick?: () => void;
  /** Optional extra controls rendered on the right before GlobalSearch */
  rightActions?: ReactNode;
  /** Optional secondary navigation row rendered inside the sticky header */
  subNav?: ReactNode;
  /** Use full-width inner container (for edge-to-edge sidebar layouts) */
  fullWidth?: boolean;
  /** Additional classes for the header element */
  className?: string;
}

export function Navbar({
  menuToggle,
  contextLabel,
  cohortSlug,
  showPromoBanner = false,
  navLinks = DEFAULT_MOBILE_LINKS,
  onSignInClick,
  rightActions,
  subNav,
  fullWidth = false,
  className,
}: NavbarProps) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { colorMode, toggleColorMode } = useTheme();
  const { user, isAuthenticated, isLoading, logout } = useAuth();
  const { pathname } = useLocation();

  const isDark = colorMode === "dark";

  // Close mobile drawer when navigating to another route
  useEffect(() => {
    setMobileOpen(false);
  }, [pathname]);

  // Close mobile drawer on Escape key
  useEffect(() => {
    if (!mobileOpen) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setMobileOpen(false);
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [mobileOpen]);

  const handleMobileLogout = async () => {
    setMobileOpen(false);
    await logout();
  };

  const authButtonClass = cn(
    "inline-flex items-center gap-2 px-3 sm:px-3.5 py-1.5 sm:py-2 rounded-xl text-sm font-semibold",
    "bg-surface-2 hover:bg-surface-3 border border-border text-foreground",
    "transition-colors duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-primary shadow-sm"
  );

  return (
    <header
      className={cn(
        "sticky top-0 z-40 w-full bg-background/95 backdrop-blur-md border-b border-border",
        className
      )}
      aria-label="Main navigation"
    >
      <div className={subNav ? "border-b border-border" : undefined}>
        <div
          className={cn(
            fullWidth
              ? "w-full px-4 sm:px-6"
              : "max-w-7xl mx-auto px-4 sm:px-6 lg:px-8"
          )}
        >
          <div className="flex items-center justify-between h-16 gap-3 sm:gap-4">
            {/* Left: Optional drawer toggle + BrandLogo + optional context label */}
            <div className="flex items-center gap-2.5 sm:gap-3 min-w-0">
              {menuToggle}

              <Link
                to="/"
                className="flex items-center shrink-0 focus:outline-none focus-visible:ring-2 focus-visible:ring-primary rounded"
                aria-label="AlgoUniversity"
              >
                <BrandLogo size="nav" />
              </Link>

              {contextLabel && (
                <>
                  <div className="hidden sm:block w-px h-5 bg-border shrink-0" />
                  <span className="hidden sm:block text-sm font-medium text-foreground truncate max-w-[140px] lg:max-w-xs">
                    {contextLabel}
                  </span>
                </>
              )}
            </div>

            {/* Center: Optional landing promo indicator */}
            {showPromoBanner && (
              <div className="hidden md:flex items-center gap-2 text-xs lg:text-sm font-medium px-3 py-1 rounded-full bg-primary/5 border border-primary/15 shrink-0">
                <span className="relative flex h-2 w-2">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75" />
                  <span className="relative inline-flex rounded-full h-2 w-2 bg-red-500" />
                </span>
                <span className="text-red-500 font-medium">Limited Seats Available —</span>
                <span className="text-red-500 font-bold">Enroll Now</span>
              </div>
            )}

            {/* Right: Optional actions + Search + Theme toggle + Auth + Mobile toggle */}
            <div className="flex items-center gap-1.5 sm:gap-2.5 shrink-0">
              {rightActions}

              <GlobalSearch cohortSlug={cohortSlug} />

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

              {isLoading ? (
                <div className="w-20 h-9 rounded-xl bg-surface-2 animate-pulse" />
              ) : isAuthenticated && user ? (
                <UserMenu />
              ) : onSignInClick ? (
                <button
                  type="button"
                  onClick={onSignInClick}
                  className={authButtonClass}
                >
                  <LogIn className="w-4 h-4 text-muted" />
                  <span>Log in</span>
                </button>
              ) : (
                <Link to="/signin" className={authButtonClass}>
                  <LogIn className="w-4 h-4 text-muted" />
                  <span>Log in</span>
                </Link>
              )}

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
      </div>

      {/* Optional secondary navigation bar (e.g., CohortPageNav, CtfHeader, Showcase) */}
      {subNav}

      {/* Mobile Menu */}
      {mobileOpen && (
        <div className="md:hidden bg-background border-t border-border px-4 py-4 space-y-3">
          {showPromoBanner && (
            <div className="flex items-center gap-2 text-xs font-medium py-2 px-3 rounded-lg bg-primary/5 border border-primary/15 mb-2">
              <span className="relative flex h-2 w-2">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75" />
                <span className="relative inline-flex rounded-full h-2 w-2 bg-red-500" />
              </span>
              <span className="text-red-500 font-medium">Limited Seats Available —</span>
              <span className="text-red-500 font-bold">Enroll Now</span>
            </div>
          )}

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
              <div className="mt-3 pt-2 border-t border-border grid grid-cols-2 sm:grid-cols-3 gap-2 text-center text-xs">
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

          {navLinks.map((link) =>
            link.href.startsWith("/") ? (
              <Link
                key={link.label}
                to={link.href}
                className={cn(
                  "block text-sm transition-colors py-1.5",
                  pathname === link.href
                    ? "text-foreground font-medium"
                    : "text-muted hover:text-foreground"
                )}
                onClick={() => setMobileOpen(false)}
              >
                {link.label}
              </Link>
            ) : (
              <a
                key={link.label}
                href={link.href}
                className="block text-sm text-muted hover:text-foreground transition-colors py-1.5"
                onClick={() => setMobileOpen(false)}
              >
                {link.label}
              </a>
            )
          )}

          <div className="pt-2 border-t border-border space-y-2">
            {!isAuthenticated ? (
              onSignInClick ? (
                <button
                  type="button"
                  onClick={() => {
                    setMobileOpen(false);
                    onSignInClick();
                  }}
                  className="inline-flex items-center justify-center gap-2 bg-surface-2 hover:bg-surface-3 border border-border text-foreground text-sm font-semibold px-4 py-2.5 rounded-lg transition-colors w-full"
                >
                  <LogIn className="w-4 h-4 text-muted" />
                  <span>Log in</span>
                </button>
              ) : (
                <Link
                  to="/signin"
                  className="inline-flex items-center justify-center gap-2 bg-surface-2 hover:bg-surface-3 border border-border text-foreground text-sm font-semibold px-4 py-2.5 rounded-lg transition-colors w-full"
                  onClick={() => setMobileOpen(false)}
                >
                  <LogIn className="w-4 h-4 text-muted" />
                  <span>Log in</span>
                </Link>
              )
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
