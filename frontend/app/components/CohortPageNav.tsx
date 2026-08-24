import { Link } from "react-router";
import {
  ArrowLeft,
  BookOpen,
  GraduationCap,
  StickyNote,
  Trophy,
  Sun,
  Moon,
  Bookmark,
  ChevronLeft,
} from "lucide-react";
import { useTheme } from "~/lib/theme";
import { GlobalSearch } from "./GlobalSearch";
import { UserMenu } from "~/components/auth";

export interface CohortPageNavProps {
  slug: string;
  cohortName?: string;
  activeTab: "hub" | "curriculum" | "knowledge-base" | "leaderboard" | "notes" | "bookmarks";
  
  /** Mobile sidebar toggle button rendered on the left */
  menuToggle?: React.ReactNode;
  
  
  /** Optional custom view toggler for the Course tab (e.g., Course vs Roadmap) */
  courseViewToggle?: React.ReactNode;
  
  /** Optional extra items to render at the end of the secondary nav */
  children?: React.ReactNode;
}

export function CohortPageNav({
  slug,
  cohortName,
  activeTab,
  menuToggle,
  courseViewToggle,
  children,
}: CohortPageNavProps) {
  const { colorMode, toggleColorMode } = useTheme();
  const isDark = colorMode === "dark";
  const tabBase =
    "flex items-center gap-1.5 px-3 py-1.5 rounded-md text-sm font-medium transition-colors";
  const tabActive = "bg-secondary text-foreground";
  const tabInactive = "text-muted hover:text-foreground hover:bg-surface-2";

  return (
    <header className="force-dark sticky top-0 z-30 border-b border-zinc-800 bg-zinc-900/90 backdrop-blur-md flex flex-col">
      {/* Top Header Row */}
      <div className="bg-zinc-900 border-b border-zinc-800 h-14 flex items-center justify-between px-4 shrink-0 z-10 w-full">
        <div className="flex items-center gap-3">
          {menuToggle}
          <div className="py-3 hidden sm:block">
            <Link to="/">
              <img src="/AlgoU_yc_white.png" alt="AlgoUniversity" className="h-8" />
            </Link>
          </div>
          {cohortName && (
            <span className="hidden md:block text-sm font-semibold text-muted ml-2 truncate max-w-[200px]">
              {cohortName}
            </span>
          )}
        </div>

        <div className={`${isDark ? "force-dark" : ""} flex items-center gap-2`}>
          <GlobalSearch cohortSlug={slug} />

          <button
            onClick={toggleColorMode}
            aria-label="Toggle color mode"
            className="w-8 h-8 flex items-center justify-center rounded-lg text-muted hover:text-foreground hover:bg-surface-2 transition-colors mr-1"
          >
            {colorMode === "dark" ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>
          
          <UserMenu />
        </div>
      </div>

      {/* Secondary Nav Tabs Row */}
      <div className="w-full px-4 h-12 flex items-center gap-1 sm:gap-4 overflow-x-auto no-scrollbar">
        <nav className="flex items-center gap-1 flex-1 min-w-max">
          {activeTab === "hub" ? (
            <Link
              to="/dashboard"
              className={`hidden sm:flex items-center gap-1.5 ${tabBase} ${tabInactive} mr-2`}
            >
              <ChevronLeft className="w-3.5 h-3.5" />
              Back to Dashboard
            </Link>
          ) : (
            <Link
              to={`/cohort/${slug}/hub`}
              className={`hidden sm:flex items-center gap-1.5 ${tabBase} ${tabInactive} mr-2`}
            >
              <ChevronLeft className="w-3.5 h-3.5" />
              Back to Hub
            </Link>
          )}

          <span className="hidden sm:block text-border mx-1">|</span>

          {courseViewToggle ? (
            courseViewToggle
          ) : (
            <Link
              to={`/cohort/${slug}/curriculum`}
              className={`${tabBase} ${activeTab === "curriculum" ? tabActive : tabInactive}`}
            >
              <GraduationCap className="w-4 h-4 shrink-0" />
              <span>Course</span>
            </Link>
          )}

          <Link
            to={`/cohort/${slug}/bookmarks`}
            className={`${tabBase} ${activeTab === "bookmarks" ? tabActive : tabInactive}`}
          >
            <Bookmark className="w-4 h-4 shrink-0" />
            <span>Bookmarks</span>
          </Link>
          <Link
            to={`/cohort/${slug}/knowledge-base`}
            className={`${tabBase} ${activeTab === "knowledge-base" ? tabActive : tabInactive}`}
          >
            <BookOpen className="w-4 h-4 shrink-0" />
            <span>Knowledge Base</span>
          </Link>
          <Link
            to={`/cohort/${slug}/leaderboard`}
            className={`${tabBase} ${activeTab === "leaderboard" ? tabActive : tabInactive}`}
          >
            <Trophy className="w-4 h-4 shrink-0" />
            <span>Leaderboard</span>
          </Link>
          <Link
            to={`/cohort/${slug}/notes`}
            className={`${tabBase} ${activeTab === "notes" ? tabActive : tabInactive}`}
          >
            <StickyNote className="w-4 h-4 shrink-0" />
            <span>My Notes</span>
          </Link>

          {children}
        </nav>
      </div>
    </header>
  );
}
