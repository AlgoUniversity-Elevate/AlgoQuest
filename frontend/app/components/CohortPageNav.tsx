// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useEffect, useRef, useState, type ReactNode } from "react";
import { Link } from "react-router";
import { motion, AnimatePresence } from "motion/react";
import {
  ArrowLeft,
  BookOpen,
  GraduationCap,
  Map as MapIcon,
  Folder,
  ChevronDown,
  StickyNote,
  Trophy,
  Sun,
  Moon,
  Bookmark,
  type LucideIcon,
} from "lucide-react";
import { useTheme } from "~/lib/theme";
import { UserMenu } from "~/components/auth";
import { GlobalSearch } from "./GlobalSearch";
import { BrandLogo } from "~/components/ui/BrandLogo";

export type CohortNavTab =
  | "curriculum"
  | "roadmap"
  | "leaderboard"
  | "knowledge-base"
  | "notes"
  | "bookmarks";

interface CohortNavItem {
  tab: CohortNavTab;
  label: string;
  to: (slug: string) => string;
  icon: LucideIcon;
}

// Roadmap deep-links into curriculum's own view switch (?view=roadmap), not a separate route.
const NAV_ITEMS: CohortNavItem[] = [
  { tab: "curriculum", label: "Course", to: (slug) => `/cohort/${slug}/curriculum`, icon: GraduationCap },
  { tab: "roadmap", label: "Roadmap", to: (slug) => `/cohort/${slug}/curriculum?view=roadmap`, icon: MapIcon },
  { tab: "leaderboard", label: "Leaderboard", to: (slug) => `/cohort/${slug}/leaderboard`, icon: Trophy },
];

// Grouped under the Resources dropdown — always rendered, never hideable, identical on every page.
const RESOURCE_ITEMS: CohortNavItem[] = [
  { tab: "knowledge-base", label: "Knowledge Base", to: (slug) => `/cohort/${slug}/knowledge-base`, icon: BookOpen },
  { tab: "notes", label: "My Notes", to: (slug) => `/cohort/${slug}/notes`, icon: StickyNote },
  { tab: "bookmarks", label: "Bookmarks", to: (slug) => `/cohort/${slug}/bookmarks`, icon: Bookmark },
];

export const COHORT_TAB_CLASS = {
  base: "flex items-center gap-1.5 px-3 py-1.5 rounded-md text-sm font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-primary/50 focus:ring-offset-2 focus:ring-offset-background",
  active: "bg-surface-3 text-foreground",
  inactive: "text-muted hover:text-foreground hover:bg-surface-2",
};

function ResourcesDropdown({ slug, activeTab }: { slug: string; activeTab?: CohortNavTab }) {
  const [isOpen, setIsOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const isActive = RESOURCE_ITEMS.some((item) => item.tab === activeTab);

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) setIsOpen(false);
    }
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") {
        setIsOpen((prev) => {
          if (prev) triggerRef.current?.focus();
          return false;
        });
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, []);

  return (
    <div className="relative shrink-0" ref={menuRef}>
      <button
        ref={triggerRef}
        type="button"
        onClick={() => setIsOpen((v) => !v)}
        aria-haspopup="true"
        aria-expanded={isOpen}
        className={`${COHORT_TAB_CLASS.base} ${isActive ? COHORT_TAB_CLASS.active : COHORT_TAB_CLASS.inactive}`}
      >
        <Folder className="w-4 h-4 shrink-0" aria-hidden="true" />
        <span className="hidden sm:inline">Resources</span>
        <ChevronDown className={`w-3.5 h-3.5 shrink-0 transition-transform ${isOpen ? "rotate-180" : ""}`} aria-hidden="true" />
      </button>

      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0, y: 8, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 8, scale: 0.96 }}
            transition={{ duration: 0.15 }}
            className="absolute right-0 mt-2 w-52 rounded-xl bg-surface-1 border border-border shadow-lg overflow-hidden z-50"
          >
            <div className="py-1">
              {RESOURCE_ITEMS.map(({ tab, label, to, icon: Icon }) => (
                <Link
                  key={tab}
                  to={to(slug)}
                  onClick={() => setIsOpen(false)}
                  aria-current={activeTab === tab ? "page" : undefined}
                  className={`flex items-center gap-3 px-4 py-2.5 text-sm transition-colors focus:outline-none focus-visible:bg-surface-2 focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-primary/50 ${
                    activeTab === tab ? "text-foreground bg-surface-2" : "text-foreground hover:bg-surface-2"
                  }`}
                >
                  <Icon className="w-4 h-4 text-muted" aria-hidden="true" />
                  {label}
                </Link>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

interface CohortPageNavProps {
  slug: string;
  cohortName: string;

  /** Whether row 2 (Back to Hub + cohort nav) renders at all. Default true; Hub sets false. */
  showPageNav?: boolean;

  /** Omit when the current page isn't one of the standard tabs (e.g. Hub) — no tab shows as active. */
  activeTab?: CohortNavTab;

  /** Complete, accessible mobile sidebar toggle button — pages own their own sidebar. */
  menuToggle?: ReactNode;

  /** Page-specific controls (e.g. Curriculum's local Course/Roadmap/Focus buttons) rendered in row 2. */
  pageControls?: ReactNode;

  /** Standard tabs to omit, for a page supplying its own equivalent via `pageControls`. */
  hideNavItems?: CohortNavTab[];
}

export function CohortPageNav({
  slug,
  cohortName,
  showPageNav = true,
  activeTab,
  menuToggle,
  pageControls,
  hideNavItems,
}: CohortPageNavProps) {
  const visiblePrimaryItems = hideNavItems
    ? NAV_ITEMS.filter((item) => !hideNavItems.includes(item.tab))
    : NAV_ITEMS;

  const { colorMode, toggleColorMode } = useTheme();

  const { base: tabBase, active: tabActive, inactive: tabInactive } = COHORT_TAB_CLASS;

  const focusRing =
    "focus:outline-none focus:ring-2 focus:ring-primary/50 focus:ring-offset-2 focus:ring-offset-background";

  return (
    <header className="sticky top-0 z-30 border-b border-border bg-background/90 backdrop-blur-md">
      {/* Row 1 — logo, cohort name, global actions. h-12 logo matches StickyHeader's canonical size. */}
      <div
        className={`w-full px-4 sm:px-6 h-14 flex items-center gap-4 ${
          showPageNav ? "border-b border-border" : ""
        }`}
      >
        {menuToggle}

        <Link to="/" aria-label="AlgoUniversity home" className={`shrink-0 rounded ${focusRing}`}>
          <BrandLogo size="nav" />
        </Link>

        <div className="hidden sm:block w-px h-5 bg-border" />

        <span className="hidden sm:block text-sm font-medium text-foreground truncate max-w-[140px] lg:max-w-xs">
          {cohortName}
        </span>

        <div className="flex-1" />

        <div className="flex items-center gap-2 shrink-0">
          <GlobalSearch cohortSlug={slug} />

          <button
            type="button"
            onClick={toggleColorMode}
            aria-label="Toggle color mode"
            className={`w-8 h-8 flex items-center justify-center rounded-lg text-muted hover:text-foreground hover:bg-surface-2 transition-colors ${focusRing}`}
          >
            {colorMode === "dark" ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>

          <UserMenu />
        </div>
      </div>

      {/* Row 2 — Back to Hub (left) + Course/Roadmap/Leaderboard/Resources (right, grouped).
          Resources sits outside the scrollable inner div — an overflow-x-auto ancestor also
          clips vertically (overflow-y computes to auto), which would cut off its dropdown panel. */}
      {showPageNav && (
        <div className="w-full px-4 sm:px-6 h-12 flex items-center">
          <nav aria-label="Cohort navigation" className="flex items-center gap-1 w-full">
            <div className="flex items-center gap-1 flex-1 min-w-0 overflow-x-auto">
              <Link to={`/cohort/${slug}/hub`} className={`${tabBase} ${tabInactive}`}>
                <ArrowLeft className="w-4 h-4 shrink-0" />
                <span className="hidden sm:inline">Back to Hub</span>
              </Link>

              <div className="ml-auto flex items-center gap-1">
                {pageControls}

                {visiblePrimaryItems.map(({ tab, label, to, icon: Icon }) => (
                  <Link
                    key={tab}
                    to={to(slug)}
                    aria-current={activeTab === tab ? "page" : undefined}
                    className={`${tabBase} ${activeTab === tab ? tabActive : tabInactive}`}
                  >
                    <Icon className="w-4 h-4 shrink-0" />
                    <span className="hidden sm:inline">{label}</span>
                  </Link>
                ))}
              </div>
            </div>

            <ResourcesDropdown slug={slug} activeTab={activeTab} />
          </nav>
        </div>
      )}
    </header>
  );
}
