// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useState, useRef, useEffect } from "react";
import { Link, useLocation } from "react-router";
import { motion, AnimatePresence } from "motion/react";
import { User, LogOut, ChevronDown, LayoutDashboard, Settings, Layers, Flag } from "lucide-react";
import { useAuth } from "~/lib/auth";
import { cn } from "~/lib/utils";

export function UserMenu() {
  const { user, logout, isLoading } = useAuth();
  const { pathname } = useLocation();
  const [isOpen, setIsOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  // Close menu when clicking outside or pressing Escape
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setIsOpen(false);
      }
    };

    document.addEventListener("mousedown", handleClickOutside);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, []);

  if (isLoading || !user) {
    return null;
  }

  const handleLogout = async () => {
    setIsOpen(false);
    await logout();
  };

  return (
    <div ref={menuRef} className="relative">
      {/* Trigger Button */}
      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        aria-expanded={isOpen}
        aria-haspopup="menu"
        aria-label={`User menu for ${user.name}`}
        className={cn(
          "flex items-center gap-2.5 px-3 py-1.5 sm:py-2 rounded-xl",
          "bg-surface-2 hover:bg-surface-3 border border-border",
          "transition-colors duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
        )}
      >
        {user.avatar ? (
          <img
            src={user.avatar}
            alt={user.name}
            className="w-6 h-6 rounded-full object-cover"
          />
        ) : (
          <div className="w-6 h-6 rounded-full bg-primary/20 flex items-center justify-center flex-shrink-0">
            <User className="w-3.5 h-3.5 text-primary" />
          </div>
        )}
        <span
          data-ph-mask
          className="text-sm font-semibold text-foreground max-w-[120px] truncate"
        >
          {user.name}
        </span>
        <ChevronDown
          className={cn(
            "w-4 h-4 text-muted transition-transform duration-200",
            isOpen && "rotate-180"
          )}
        />
      </button>

      {/* Dropdown Menu */}
      <AnimatePresence>
        {isOpen && (
          <motion.div
            role="menu"
            aria-orientation="vertical"
            initial={{ opacity: 0, y: 6, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 6, scale: 0.98 }}
            transition={{ duration: 0.15, ease: "easeOut" }}
            className="absolute right-0 mt-2 w-60 rounded-2xl bg-card border border-border shadow-2xl overflow-hidden z-50 py-1"
          >
            {/* User Info Header */}
            <div className="px-4 py-3 border-b border-border" data-ph-no-autocapture>
              <p data-ph-mask className="text-sm font-bold text-foreground truncate">{user.name}</p>
              <p data-ph-mask className="text-xs text-muted truncate mt-0.5">{user.email}</p>
            </div>

            {/* Menu Items */}
            <div className="py-1">
              {pathname !== "/dashboard" && (
                <Link
                  to="/dashboard"
                  role="menuitem"
                  onClick={() => setIsOpen(false)}
                  className="w-full flex items-center gap-3 px-4 py-2.5 text-sm text-foreground hover:bg-surface-2 transition-colors focus:outline-none focus:bg-surface-2"
                >
                  <LayoutDashboard className="w-4 h-4 text-muted flex-shrink-0" />
                  <span>Dashboard</span>
                </Link>
              )}
              <Link
                to="/showcase"
                role="menuitem"
                onClick={() => setIsOpen(false)}
                className="w-full flex items-center gap-3 px-4 py-2.5 text-sm text-foreground hover:bg-surface-2 transition-colors focus:outline-none focus:bg-surface-2"
              >
                <Layers className="w-4 h-4 text-muted flex-shrink-0" />
                <span>Showcase</span>
              </Link>
              <Link
                to="/ctf"
                role="menuitem"
                onClick={() => setIsOpen(false)}
                className="w-full flex items-center gap-3 px-4 py-2.5 text-sm text-foreground hover:bg-surface-2 transition-colors focus:outline-none focus:bg-surface-2"
              >
                <Flag className="w-4 h-4 text-muted flex-shrink-0" />
                <span>CTF Arena</span>
              </Link>
              <Link
                to="/profile"
                role="menuitem"
                onClick={() => setIsOpen(false)}
                className="w-full flex items-center gap-3 px-4 py-2.5 text-sm text-foreground hover:bg-surface-2 transition-colors focus:outline-none focus:bg-surface-2"
              >
                <Settings className="w-4 h-4 text-muted flex-shrink-0" />
                <span>Profile</span>
              </Link>

              {/* Divider */}
              <div className="my-1 border-t border-border" />

              {/* Sign out */}
              <button
                type="button"
                role="menuitem"
                onClick={handleLogout}
                className="w-full flex items-center gap-3 px-4 py-2.5 text-sm text-foreground hover:bg-surface-2 transition-colors focus:outline-none focus:bg-surface-2 text-left"
              >
                <LogOut className="w-4 h-4 text-muted flex-shrink-0" />
                <span>Sign out</span>
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
