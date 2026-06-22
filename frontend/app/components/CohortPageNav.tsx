import { Link } from "react-router";
import {
  ArrowLeft,
  BookOpen,
  GraduationCap,
  MessageSquare,
  StickyNote,
  Trophy,
} from "lucide-react";

interface CohortPageNavProps {
  slug: string;
  cohortName: string;
  activeTab: "curriculum" | "knowledge-base" | "leaderboard" | "notes" | "discussion";

  /** Mobile sidebar toggle button rendered on the left */
  menuToggle?: React.ReactNode;
}

export function CohortPageNav({
  slug,
  cohortName,
  activeTab,
  menuToggle,
}: CohortPageNavProps) {
  const tabBase =
    "flex items-center gap-1.5 px-3 py-1.5 rounded-md text-sm font-medium transition-colors";
  const tabActive = "bg-secondary text-foreground";
  const tabInactive = "text-muted hover:text-foreground hover:bg-surface-2";

  return (
    <header className="sticky top-0 z-30 border-b border-border/50 bg-background/95 backdrop-blur-md">
      <div className="max-w-[1200px] mx-auto px-4 sm:px-6 h-14 flex items-center gap-4">
        {menuToggle}

        <Link
          to={`/cohort/${slug}/hub`}
          className="hidden sm:flex items-center gap-1.5 text-sm text-muted hover:text-foreground transition-colors"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          Back to Hub
        </Link>

        <div className="hidden sm:block w-px h-4 bg-border" />

        <span className="hidden sm:block text-sm font-medium text-foreground truncate max-w-[180px]">
          {cohortName}
        </span>

        <div className="w-px h-5 bg-border hidden sm:block" />

        <span className="text-sm font-medium text-foreground truncate hidden sm:block max-w-[140px] lg:max-w-xs">
          {cohortName}
        </span>

        <div className="flex-1" />

        <nav className="flex items-center gap-1">
          <Link
            to={`/cohort/${slug}/curriculum`}
            className={`${tabBase} ${activeTab === "curriculum" ? tabActive : tabInactive}`}
          >
            <GraduationCap className="w-4 h-4 shrink-0" />
            <span className="hidden xs:inline sm:inline">Course</span>
          </Link>
          <Link
            to={`/cohort/${slug}/knowledge-base`}
            className={`${tabBase} ${activeTab === "knowledge-base" ? tabActive : tabInactive}`}
          >
            <BookOpen className="w-4 h-4 shrink-0" />
            <span className="hidden xs:inline sm:inline">Knowledge Base</span>
          </Link>
          <Link
            to={`/cohort/${slug}/discussion`}
            className={`${tabBase} ${activeTab === "discussion" ? tabActive : tabInactive}`}
          >
            <MessageSquare className="w-4 h-4 shrink-0" />
            <span className="hidden xs:inline sm:inline">Discussion</span>
          </Link>
          <Link
            to={`/cohort/${slug}/leaderboard`}
            className={`${tabBase} ${activeTab === "leaderboard" ? tabActive : tabInactive}`}
          >
            <Trophy className="w-4 h-4 shrink-0" />
            <span className="hidden xs:inline sm:inline">Leaderboard</span>
          </Link>

          <Link
            to={`/cohort/${slug}/notes`}
            className={`${tabBase} ${activeTab === "notes" ? tabActive : tabInactive}`}
          >
            <StickyNote className="w-4 h-4 shrink-0" />
            <span className="hidden xs:inline sm:inline">My Notes</span>
          </Link>
        </nav>
      </div>
    </header>
  );
}
