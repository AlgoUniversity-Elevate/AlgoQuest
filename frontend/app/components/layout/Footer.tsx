"use client";

import { Link } from "react-router";
import { Mail, Phone } from "lucide-react";
import { useTheme } from "~/lib/theme";

// Default values (used when contact data isn't provided)
const DEFAULT_CONTACT = {
  email: "contact@algoelevate.ai",
  phone: "+91 8790191552",
  footerTagline: "5,000+ engineers trained. 85%+ placement rate.",
};

interface FooterProps {
  variant?: "default" | "minimal";
  contact?: {
    email: string;
    phone: string;
    footerTagline: string;
  } | null;
}

export function Footer({ variant = "default", contact }: FooterProps) {
  const { colorMode } = useTheme();
  const email = contact?.email || DEFAULT_CONTACT.email;
  const phone = contact?.phone || DEFAULT_CONTACT.phone;
  const tagline = contact?.footerTagline || DEFAULT_CONTACT.footerTagline;
  const isDark = colorMode === "dark";
  const logoSrc = isDark ? "/AlgoU_yc_white.png" : "/AlgoU_yc_black.png";
  const footerClassName = isDark
    ? "bg-black border-white/10"
    : "bg-white border-zinc-200";
  const headingClassName = isDark ? "text-white" : "text-zinc-950";
  const linkClassName = isDark ? "text-gray-400" : "text-zinc-600";
  const mutedClassName = isDark ? "text-gray-400" : "text-zinc-600";
  const subtleClassName = isDark ? "text-gray-500" : "text-zinc-500";
  const bottomBorderClassName = isDark ? "border-white/10" : "border-zinc-200";

  // Format phone for tel: link (remove spaces)
  const phoneLink = phone.replace(/\s/g, "");

  if (variant === "minimal") {
    return (
      <footer className={`border-t py-8 ${footerClassName}`}>
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col md:flex-row justify-between items-center gap-4">
            <Link to="/">
              <img src={logoSrc} alt="AlgoUniversity" className="h-8" />
            </Link>
            <div className="flex items-center gap-6 text-sm">
              <Link to="/privacy" className={`${linkClassName} hover:text-primary transition-colors`}>
                Privacy Policy
              </Link>
              <a href={`mailto:${email}`} className={`${linkClassName} hover:text-primary transition-colors`}>
                Contact
              </a>
            </div>
            <p className={`${subtleClassName} text-sm`}>
              © {new Date().getFullYear()} AlgoUniversity. All rights reserved.
            </p>
          </div>
        </div>
      </footer>
    );
  }

  return (
    <footer className={`border-t ${footerClassName}`}>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 lg:py-16">
        <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-8 lg:gap-12 mb-12">
          {/* Brand */}
          <div>
            <div className="mb-4">
              <Link to="/">
                <img src={logoSrc} alt="AlgoUniversity" className="h-12" />
              </Link>
            </div>
            <p className={`${mutedClassName} text-sm`}>
              Transform your career with cohort-based learning programs taught by FAANG engineers.
            </p>
          </div>

          {/* Program */}
          <div>
            <h4 className={`${headingClassName} font-semibold mb-4`}>Program</h4>
            <ul className="space-y-2">
              <li>
                <a href="/#cohorts" className={`${linkClassName} hover:text-primary transition-colors text-sm`}>
                  Cohorts
                </a>
              </li>
              {/* <li>
                <a href="/#features" className="text-gray-400 hover:text-primary transition-colors text-sm">
                  Features
                </a>
              </li> */}
              <li>
                <Link to="/faq" className={`${linkClassName} hover:text-primary transition-colors text-sm`}>
                  FAQ
                </Link>
              </li>
            </ul>
          </div>

          {/* Resources */}
          <div>
            <h4 className={`${headingClassName} font-semibold mb-4`}>Resources</h4>
            <ul className="space-y-2">
              <li>
                <a
                  href="https://www.algouniversity.com/"
                  target="_blank"
                  rel="noopener noreferrer"
                  className={`${linkClassName} hover:text-primary transition-colors text-sm`}
                >
                  AlgoUniversity
                </a>
              </li>
              <li>
                <Link to="/privacy" className={`${linkClassName} hover:text-primary transition-colors text-sm`}>
                  Privacy Policy
                </Link>
              </li>
            </ul>
          </div>

          {/* Contact */}
          <div>
            <h4 className={`${headingClassName} font-semibold mb-4`}>Contact</h4>
            <ul className="space-y-3">
              <li>
                <a
                  href={`mailto:${email}`}
                  className={`${linkClassName} hover:text-primary transition-colors text-sm flex items-center gap-2`}
                >
                  <Mail size={16} />
                  {email}
                </a>
              </li>
              <li>
                <a
                  href={`tel:${phoneLink}`}
                  className={`${linkClassName} hover:text-primary transition-colors text-sm flex items-center gap-2`}
                >
                  <Phone size={16} />
                  {phone}
                </a>
              </li>
            </ul>
          </div>
        </div>

        {/* Bottom bar */}
        <div className={`border-t pt-8 ${bottomBorderClassName}`}>
          <div className="flex flex-col md:flex-row justify-between items-center gap-4 text-center md:text-left">
            <p className={`${mutedClassName} text-sm`}>
              {tagline}
            </p>
            <p className={`${subtleClassName} text-sm`}>
              © {new Date().getFullYear()} AlgoUniversity. All rights reserved.
            </p>
          </div>
        </div>
      </div>
    </footer>
  );
}
