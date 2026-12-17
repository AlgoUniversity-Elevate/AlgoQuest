// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { Link } from "react-router";
import { BrandLogo } from "~/components/ui/BrandLogo";
import { openCookiePreferences, useOptionalConsent } from "~/lib/consent";

interface FooterProps {
  variant?: "default" | "minimal";
  contact?: {
    email: string;
    phone: string;
    footerTagline: string;
  } | null;
}

export function Footer({ variant = "default" }: FooterProps) {
  const year = 2026;
  const consent = useOptionalConsent();
  const handleOpenCookieSettings = () => {
    if (consent) {
      consent.openPreferences();
    } else {
      openCookiePreferences();
    }
  };

  if (variant === "minimal") {
    return (
      <footer className="bg-background border-t border-border py-8 px-4" aria-label="Footer">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row justify-between items-center gap-4 text-xs text-muted">
          <p>&copy; {year} AlgoQuest</p>
          <div className="flex items-center gap-4">
            <Link to="/privacy" className="hover:text-foreground transition-colors duration-200">
              Privacy Policy
            </Link>
            <button
              type="button"
              onClick={handleOpenCookieSettings}
              className="hover:text-foreground transition-colors duration-200"
            >
              Cookie settings
            </button>
          </div>
        </div>
      </footer>
    );
  }

  return (
    <footer className="bg-background border-t border-border" aria-label="Footer">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-16 pb-12">
        {/* Top layout: Brand on left, Navigation & Contact on right */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 mb-16">

          {/* Left Brand + AlgoUniversity Logo */}
          <div className="lg:col-span-5 max-w-sm">
            <p className="text-muted text-sm leading-relaxed mb-6">
              Make your next move in software engineering with guided learning, practical work, and a community beside you.
            </p>
            
            {/* AlgoUniversity logo image only */}
            <div>
              <Link to="/" className="inline-block focus:outline-none focus-visible:ring-2 focus-visible:ring-primary rounded">
                <BrandLogo size="footer" />
              </Link>
            </div>
          </div>

          {/* Right Navigation & Contact Columns */}
          <div className="lg:col-span-7 grid grid-cols-2 sm:grid-cols-3 gap-8 sm:gap-12">
            
            {/* EXPLORE */}
            <div>
              <h4 className="text-xs uppercase tracking-[0.15em] text-foreground font-semibold mb-4">
                Explore
              </h4>
              <ul className="space-y-3">
                <li>
                  <a
                    href="#programs"
                    className="text-sm text-muted hover:text-foreground transition-colors duration-200"
                  >
                    Programs
                  </a>
                </li>
                <li>
                  <a
                    href="#learning-model"
                    className="text-sm text-muted hover:text-foreground transition-colors duration-200"
                  >
                    The journey
                  </a>
                </li>
                <li>
                  <a
                    href="#how-it-works"
                    className="text-sm text-muted hover:text-foreground transition-colors duration-200"
                  >
                    Learning formats
                  </a>
                </li>
              </ul>
            </div>

            {/* QUESTIONS */}
            <div>
              <h4 className="text-xs uppercase tracking-[0.15em] text-foreground font-semibold mb-4">
                Questions
              </h4>
              <ul className="space-y-3">
                <li>
                  <Link
                    to="/faq"
                    className="text-sm text-muted hover:text-foreground transition-colors duration-200"
                  >
                    FAQ
                  </Link>
                </li>
              </ul>
            </div>

            {/* CONTACT */}
            <div>
              <h4 className="text-xs uppercase tracking-[0.15em] text-foreground font-semibold mb-4">
                Contact
              </h4>
              <ul className="space-y-3">
                <li>
                  <a
                    href="mailto:contact@example.com"
                    className="text-sm text-muted hover:text-foreground transition-colors duration-200 block break-all"
                  >
                    contact@example.com
                  </a>
                </li>
              </ul>
            </div>

          </div>

        </div>

        {/* Bottom divider and copyright bar */}
        <div className="border-t border-border pt-6 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3">
          <p className="text-xs text-muted">
            &copy; {year} AlgoQuest
          </p>
          <div className="flex flex-wrap items-center gap-4 text-xs text-muted">
            <Link
              to="/privacy"
              className="hover:text-foreground transition-colors duration-200"
            >
              Privacy Policy
            </Link>
            <button
              type="button"
              onClick={handleOpenCookieSettings}
              className="hover:text-foreground transition-colors duration-200"
            >
              Cookie settings
            </button>
            <span>Learn with purpose. Build with people.</span>
          </div>
        </div>
      </div>
    </footer>
  );
}

