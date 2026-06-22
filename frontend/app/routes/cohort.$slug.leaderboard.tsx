import { useEffect, useState, useCallback, useRef } from "react";
import { Link, useParams, useNavigate } from "react-router";
import { useAuth } from "~/lib/auth";
import { api, type LeaderboardEntry, type LeaderboardResponse } from "~/lib/api";
import {
  Trophy,
  Medal,
  Flame,
  BookOpen,
  Brain,
  ChevronLeft,
  ChevronRight,
  Loader2,
  Users,
  Star,
  Crown,
  Zap,
  LayoutDashboard,
  Layers,
  User,
  LogOut,
  Target,
} from "lucide-react";

export function meta() {
  return [{ title: "Leaderboard — AlgoUniversity" }];
}

// ─── User initials helper ─────────────────────────────────────────────────────
function getInitials(name: string) {
  return name
    .split(" ")
    .map((n) => n[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();
}

// ─── Top Navigation Bar ───────────────────────────────────────────────────────
function TopNav({
  slug,
  cohortName,
}: {
  slug: string;
  cohortName: string;
}) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  // Close dropdown on outside click
  useEffect(() => {
    function handleClick(e: MouseEvent) {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setDropdownOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClick);
    return () => document.removeEventListener("mousedown", handleClick);
  }, []);

  const handleLogout = async () => {
    setDropdownOpen(false);
    await logout();
    navigate("/");
  };

  const userInitials = user ? getInitials(user.name || user.email) : "?";

  const tabBase =
    "text-sm font-medium transition-colors duration-150 hover:text-foreground";
  const tabInactive = "text-muted";
  const tabActive =
    "text-foreground bg-secondary rounded-md px-3 py-1.5";

  return (
    <header className="sticky top-0 z-30 border-b border-border/50 bg-background/95 backdrop-blur-md">
      {/* ── Header ── */}
      <header className="bg-surface-1 border-b border-border h-16 flex items-center justify-between px-4 shrink-0 z-10">
        <div className="flex items-center gap-3">
          <button

            className="lg:hidden p-1.5 rounded-lg text-muted hover:text-foreground hover:bg-surface-2 transition-colors"
            aria-label="Toggle sidebar"
          >
          </button>
          <div className="py-3">
            <Link to="/">
              <img src="/AlgoU_yc_white.png" alt="AlgoUniversity" className="h-12" />
            </Link>
          </div>
        </div>

        {/* Right: user avatar + dropdown */}
        <div className="relative shrink-0" ref={dropdownRef}>
          <button
            id="user-menu-btn"
            onClick={() => setDropdownOpen((o) => !o)}
            className="w-9 h-9 rounded-full bg-primary flex items-center justify-center text-white text-sm font-bold hover:bg-primary/90 transition-colors focus:outline-none focus:ring-2 focus:ring-primary/50 focus:ring-offset-2 focus:ring-offset-background"
            aria-label="User menu"
            aria-haspopup="true"
            aria-expanded={dropdownOpen}
          >
            {userInitials}
          </button>

          {/* Dropdown */}
          {dropdownOpen && (
            <div className="absolute right-0 top-full mt-2 w-52 rounded-xl border border-border bg-surface-1 shadow-xl shadow-black/40 overflow-hidden z-50">
              {/* User info */}
              <div className="px-4 py-3 border-b border-border/50">
                <p className="text-sm font-semibold text-foreground truncate">
                  {user?.name || "User"}
                </p>
                <p className="text-xs text-muted truncate mt-0.5">
                  {user?.email || ""}
                </p>
              </div>

              {/* Menu items */}
              <div className="py-1.5">
                <Link
                  to="/dashboard"
                  onClick={() => setDropdownOpen(false)}
                  className="flex items-center gap-3 px-4 py-2.5 text-sm text-foreground hover:bg-surface-2 transition-colors"
                >
                  <LayoutDashboard className="w-4 h-4 text-muted" />
                  Dashboard
                </Link>
                <Link
                  to="/showcase"
                  onClick={() => setDropdownOpen(false)}
                  className="flex items-center gap-3 px-4 py-2.5 text-sm text-foreground hover:bg-surface-2 transition-colors"
                >
                  <Layers className="w-4 h-4 text-muted" />
                  Showcase
                </Link>
                <Link
                  to="/profile"
                  onClick={() => setDropdownOpen(false)}
                  className="flex items-center gap-3 px-4 py-2.5 text-sm text-foreground hover:bg-surface-2 transition-colors"
                >
                  <User className="w-4 h-4 text-muted" />
                  Profile
                </Link>
              </div>

              {/* Sign out */}
              <div className="border-t border-border/50 py-1.5">
                <button
                  onClick={handleLogout}
                  className="w-full flex items-center gap-3 px-4 py-2.5 text-sm text-primary hover:bg-primary/5 transition-colors"
                >
                  <LogOut className="w-4 h-4" />
                  Sign out
                </button>
              </div>
            </div>
          )}
        </div>

      </header>

      <div className="w-full px-4 h-12 flex items-center gap-4">
        {/* Logo */}
        <div className="bg-surface-1 border-b border-border">
        </div>

        {/* Center nav */}
        <nav className="flex items-center gap-1 flex-1">
          {/* Back to Hub — hidden on mobile */}
          <Link
            to={`/cohort/${slug}/hub`}
            className={`hidden sm:flex items-center gap-1.5 ${tabBase} ${tabInactive} mr-2`}
          >
            <ChevronLeft className="w-3.5 h-3.5" />
            Back to Hub
          </Link>

          {/* Divider */}
          <span className="hidden sm:block text-border mx-1">|</span>

          <Link
            to={`/cohort/${slug}/curriculum`}
            className={`${tabBase} ${tabInactive} px-3 py-1.5`}
          >
            Course
          </Link>

          <Link
            to={`/cohort/${slug}/knowledge-base`}
            className={`${tabBase} ${tabInactive} px-3 py-1.5`}
          >
            Knowledge Base
          </Link>

          {/* Active: Leaderboard */}
          <span className={`${tabBase} ${tabActive}`}>
            Leaderboard
          </span>
        </nav>
      </div>
    </header>
  );
}

// ─── Avatar ───────────────────────────────────────────────────────────────────
function Avatar({
  src,
  name,
  size = "md",
  ring,
}: {
  src: string;
  name: string;
  size?: "sm" | "md" | "lg" | "xl" | "2xl";
  ring?: "gold" | "silver" | "bronze";
}) {
  const sizes: Record<string, string> = {
    sm: "w-8 h-8 text-[11px]",
    md: "w-10 h-10 text-sm",
    lg: "w-14 h-14 text-base",
    xl: "w-20 h-20 text-xl",
    "2xl": "w-24 h-24 text-2xl",
  };
  const rings: Record<string, string> = {
    gold: "ring-[3px] ring-yellow-400 ring-offset-2 ring-offset-background shadow-[0_0_24px_rgba(250,204,21,0.45)]",
    silver: "ring-[3px] ring-slate-400 ring-offset-2 ring-offset-background shadow-[0_0_18px_rgba(148,163,184,0.35)]",
    bronze: "ring-[3px] ring-amber-500 ring-offset-2 ring-offset-background shadow-[0_0_18px_rgba(217,119,6,0.35)]",
  };
  const gradients: Record<string, string> = {
    gold: "from-yellow-500 to-yellow-700",
    silver: "from-slate-400 to-slate-600",
    bronze: "from-amber-500 to-amber-700",
    default: "from-primary/70 to-primary",
  };
  const initials = getInitials(name);

  if (src) {
    return (
      <img
        src={src}
        alt={name}
        className={`${sizes[size]} rounded-full object-cover shrink-0 ${ring ? rings[ring] : ""}`}
      />
    );
  }
  return (
    <div
      className={`${sizes[size]} rounded-full bg-gradient-to-br ${ring ? gradients[ring] : gradients.default
        } flex items-center justify-center font-bold text-white shrink-0 ${ring ? rings[ring] : ""}`}
    >
      {initials || "?"}
    </div>
  );
}

// ─── Podium Card ──────────────────────────────────────────────────────────────
function PodiumCard({
  entry,
  position,
}: {
  entry: LeaderboardEntry;
  position: "first" | "second" | "third";
}) {
  const cfg = {
    first: {
      liftClass: "-mt-10 z-10",
      pedestalH: "h-32",
      avatarSize: "2xl" as const,
      ring: "gold" as const,
      rankNum: 1,
      rankBg: "bg-yellow-400 text-black",
      nameSize: "text-base font-bold",
      ptsColor: "text-yellow-400",
      pedestalGrad: "from-yellow-500/20 via-yellow-600/8 to-transparent",
      pedestalBorder: "border-t-2 border-yellow-500/50 border-x border-yellow-500/20",
      shadow: "shadow-[0_-4px_32px_rgba(250,204,21,0.12)]",
      watermark: "text-yellow-400/8",
    },
    second: {
      liftClass: "",
      pedestalH: "h-20",
      avatarSize: "xl" as const,
      ring: "silver" as const,
      rankNum: 2,
      rankBg: "bg-slate-300 text-black",
      nameSize: "text-sm font-semibold",
      ptsColor: "text-slate-300",
      pedestalGrad: "from-slate-400/20 via-slate-500/8 to-transparent",
      pedestalBorder: "border-t-2 border-slate-400/50 border-x border-slate-400/20",
      shadow: "shadow-[0_-4px_24px_rgba(148,163,184,0.10)]",
      watermark: "text-slate-400/8",
    },
    third: {
      liftClass: "",
      pedestalH: "h-14",
      avatarSize: "xl" as const,
      ring: "bronze" as const,
      rankNum: 3,
      rankBg: "bg-amber-500 text-black",
      nameSize: "text-sm font-semibold",
      ptsColor: "text-amber-500",
      pedestalGrad: "from-amber-600/20 via-amber-700/8 to-transparent",
      pedestalBorder: "border-t-2 border-amber-500/50 border-x border-amber-500/20",
      shadow: "shadow-[0_-4px_20px_rgba(217,119,6,0.10)]",
      watermark: "text-amber-500/8",
    },
  } as const;

  const c = cfg[position];

  return (
    <div className={`flex flex-col items-center gap-2.5 flex-1 max-w-[160px] ${c.liftClass}`}>
      {position === "first" && (
        <Crown className="w-6 h-6 text-yellow-400 drop-shadow-[0_0_10px_rgba(250,204,21,0.9)]" />
      )}

      <div className="relative">
        <Avatar src={entry.avatar} name={entry.name} size={c.avatarSize} ring={c.ring} />
        <span
          className={`absolute -bottom-1.5 -right-1.5 w-6 h-6 rounded-full flex items-center justify-center text-xs font-black shadow-md ${c.rankBg}`}
        >
          {c.rankNum}
        </span>
        {entry.isCurrentUser && (
          <span className="absolute -top-1 -left-1 text-[8px] font-black bg-primary text-white rounded-full px-1 leading-tight shadow">
            YOU
          </span>
        )}
      </div>

      <div className="text-center">
        <p className={`${c.nameSize} text-foreground truncate max-w-[130px]`}>
          {entry.name}
        </p>
        <p className={`text-xs font-bold ${c.ptsColor}`}>
          {entry.score.toLocaleString()} pts
        </p>
      </div>

      <div
        className={`w-full ${c.pedestalH} rounded-t-2xl ${c.pedestalBorder} bg-gradient-to-b ${c.pedestalGrad} ${c.shadow} backdrop-blur-sm flex items-start justify-center pt-3 overflow-hidden`}
      >
        <span className={`text-7xl font-black ${c.watermark} select-none`}>
          {c.rankNum}
        </span>
      </div>
    </div>
  );
}

// ─── Your Performance Card ────────────────────────────────────────────────────
function PerformanceCard({
  entry,
  totalMembers,
}: {
  entry: LeaderboardEntry;
  totalMembers: number;
}) {
  const topPercent =
    entry.percentile !== null ? (100 - entry.percentile).toFixed(0) : null;

  // Points breakdown (derived from score components)
  const lessonPts = entry.lessonsCompleted * 10;
  const mcqPts = entry.mcqScore * 5;
  const streakPts = entry.totalActiveDays * 3;

  return (
    <div className="relative overflow-hidden rounded-xl border border-border bg-surface-1 p-6">
      {/* Decorative glow */}
      <div className="absolute top-0 right-0 w-64 h-64 bg-primary/5 rounded-full blur-3xl pointer-events-none -mr-20 -mt-20" />

      <p className="text-xs font-bold text-muted uppercase tracking-widest mb-5">
        Your Performance
      </p>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-0 divide-y md:divide-y-0 md:divide-x divide-border">
        {/* Rank */}
        <div className="pb-5 md:pb-0 md:pr-6">
          <p className="text-[10px] font-bold text-muted uppercase tracking-widest mb-1">
            Rank
          </p>
          {entry.score === 0 ? (
            <>
              <p className="text-4xl font-black text-muted/40 tabular-nums leading-none mb-1.5">—</p>
              <p className="text-xs text-yellow-500 font-medium">Earn points to rank</p>
            </>
          ) : (
            <p className="text-4xl font-black text-foreground tabular-nums leading-none mb-1.5">
              #{entry.rank}
            </p>
          )}
        </div>

        {/* Total Points */}
        <div className="pb-5 md:pb-0 md:px-6">
          <p className="text-[10px] font-bold text-muted uppercase tracking-widest mb-1">
            Total Points
          </p>
          <p className="text-4xl font-black text-primary tabular-nums leading-none mb-1.5">
            {entry.score.toLocaleString()}
          </p>
          {topPercent !== null && (
            <p className="text-xs text-muted">Top {topPercent}% of cohort</p>
          )}
        </div>

        {/* Points Breakdown — spans 2 cols on md */}
        <div className="pt-5 md:pt-0 md:pl-6 col-span-2">
          <p className="text-[10px] font-bold text-muted uppercase tracking-widest mb-3">
            Points Breakdown
          </p>
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-2 text-sm text-muted">
                <BookOpen className="w-3.5 h-3.5 text-blue-400" />
                Lessons
              </span>
              <span className="text-sm font-semibold text-foreground tabular-nums">
                {lessonPts}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-2 text-sm text-muted">
                <Target className="w-3.5 h-3.5 text-green-400" />
                MCQ Accuracy
              </span>
              <span className="text-sm font-semibold text-foreground tabular-nums">
                {mcqPts}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-2 text-sm text-muted">
                <Flame className="w-3.5 h-3.5 text-orange-400" />
                Streaks
              </span>
              <span className="text-sm font-semibold text-foreground tabular-nums">
                {streakPts}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// ─── Rankings Row ─────────────────────────────────────────────────────────────
function RankingRow({ entry }: { entry: LeaderboardEntry }) {
  const isMe = entry.isCurrentUser;
  return (
    <div
      className={`grid grid-cols-12 items-center px-4 py-3.5 transition-colors duration-150 ${isMe
          ? "bg-primary/5 border-l-2 border-primary"
          : "hover:bg-surface-2/60"
        }`}
    >
      {/* Rank */}
      <div className="col-span-1">
        {entry.score === 0 ? (
          <span className="text-sm font-bold tabular-nums text-muted/40">—</span>
        ) : (
          <span className={`text-sm font-bold tabular-nums ${isMe ? "text-primary" : "text-muted"}`}>
            #{entry.rank}
          </span>
        )}
      </div>

      {/* Student */}
      <div className="col-span-5 sm:col-span-5 flex items-center gap-2.5 min-w-0">
        <div className="relative shrink-0">
          <Avatar src={entry.avatar} name={entry.name} size="sm" />
          {isMe && (
            <span className="absolute -top-1 -right-1 text-[7px] font-black bg-primary text-white rounded-full px-0.5 leading-tight">
              YOU
            </span>
          )}
        </div>
        <span className={`text-sm font-medium truncate ${isMe ? "text-primary" : "text-foreground"}`}>
          {entry.name}
        </span>
      </div>

      {/* Lessons — hidden mobile */}
      <div className="hidden sm:block col-span-2 text-center">
        <span className="text-sm font-semibold text-foreground tabular-nums">
          {entry.lessonsCompleted}
        </span>
      </div>

      {/* Streak — hidden mobile */}
      <div className="hidden sm:flex col-span-2 justify-center items-center gap-1.5">
        <Flame className="w-3.5 h-3.5 text-orange-400 shrink-0" />
        <span className="text-sm font-semibold text-orange-400 tabular-nums">
          {entry.currentStreak}
        </span>
      </div>

      {/* Points */}
      <div className="col-span-6 sm:col-span-2 flex justify-end">
        <span className="text-sm font-bold text-primary tabular-nums">
          {entry.score.toLocaleString()}
        </span>
      </div>
    </div>
  );
}

// ─── Loading Skeleton ─────────────────────────────────────────────────────────
function LoadingSkeleton() {
  return (
    <div className="space-y-6 animate-pulse">
      <div className="h-5 w-32 bg-surface-3 rounded-full mx-auto" />
      <div className="h-8 w-64 bg-surface-3 rounded-lg mx-auto" />
      <div className="h-4 w-48 bg-surface-3 rounded-full mx-auto" />
      <div className="h-24 rounded-xl bg-surface-2" />
      <div className="h-40 rounded-xl bg-surface-2" />
      <div className="flex items-end justify-center gap-4 pt-4">
        {[80, 130, 56].map((h, i) => (
          <div key={i} className="flex flex-col items-center gap-3">
            <div className={`rounded-full bg-surface-3 ${i === 1 ? "w-24 h-24" : "w-20 h-20"}`} />
            <div className="w-20 h-3 rounded-full bg-surface-3" />
            <div className="w-32 rounded-t-2xl bg-surface-2" style={{ height: h }} />
          </div>
        ))}
      </div>
      {Array.from({ length: 6 }).map((_, i) => (
        <div key={i} className="h-14 rounded bg-surface-2" />
      ))}
    </div>
  );
}

// ─── Helpers ─────────────────────────────────────────────────────────────────

/** Merge podium + paged entries + current user into one deduplicated sorted list */
function getAllEntries(data: LeaderboardResponse): LeaderboardEntry[] {
  const seen = new Set<number>();
  const all: LeaderboardEntry[] = [];
  for (const e of [...data.podium, ...data.entries]) {
    if (!seen.has(e.userId)) {
      seen.add(e.userId);
      all.push(e);
    }
  }
  if (data.currentUserEntry && !seen.has(data.currentUserEntry.userId)) {
    all.push(data.currentUserEntry);
  }
  return all.sort((a, b) => a.rank - b.rank);
}

interface LeaderboardVisibility {
  isQualified: boolean;
  podiumEntries: LeaderboardEntry[];  // top 1-3 qualified
  tableEntries: LeaderboardEntry[];   // ranks 4-10 qualified
  currentUserInTop10: boolean;
}

/**
 * Leaderboard activates when:
 *   >= 1 person with score >= 3
 *   >= 2 people with score >= 2
 *   >= 3 people with score >= 1
 * Only entries with score >= 3 are shown on the board.
 */
function computeVisibility(data: LeaderboardResponse): LeaderboardVisibility {
  const all = getAllEntries(data);

  const qualifiedEntries = all.filter((e) => e.score >= 3).sort((a, b) => a.rank - b.rank);
  const almostEntries = all.filter((e) => e.score >= 2);
  const anyEntries = all.filter((e) => e.score >= 1);

  const isQualified =
    qualifiedEntries.length >= 1 &&
    almostEntries.length >= 2 &&
    anyEntries.length >= 3;

  if (!isQualified) {
    return {
      isQualified: false,
      podiumEntries: [],
      tableEntries: [],
      currentUserInTop10: false,
    };
  }

  const top10 = qualifiedEntries.slice(0, 10);
  const podiumEntries = top10.slice(0, 3);
  const tableEntries = top10.slice(3);
  const myEntry = data.currentUserEntry;
  const currentUserInTop10 = !!myEntry && top10.some((e) => e.userId === myEntry.userId);

  return { isQualified: true, podiumEntries, tableEntries, currentUserInTop10 };
}

// ─── Empty Leaderboard Screen ─────────────────────────────────────────────────
function NoLeaderboardScreen() {
  return (
    <div className="flex flex-col items-center text-center px-4 py-16 max-w-sm mx-auto">
      <div className="w-20 h-20 rounded-2xl bg-surface-2 border border-border flex items-center justify-center mx-auto mb-6">
        <Users className="w-10 h-10 text-muted" />
      </div>
      <h2 className="text-2xl font-bold text-foreground mb-3">No one's here yet</h2>
      <p className="text-muted text-sm">
        Be the first to earn points and claim the top spot!
      </p>
    </div>
  );
}


// ─── My Ranking Card (user outside Top 10) ───────────────────────────────────
function MyRankingCard({ entry }: { entry: LeaderboardEntry }) {
  const isUnranked = entry.score < 3;
  return (
    <div className="rounded-xl border border-primary/30 bg-primary/5 p-5 flex items-center gap-4">
      <div className="relative shrink-0">
        <Avatar src={entry.avatar} name={entry.name} size="lg" />
        <span className="absolute -top-1 -left-1 text-[8px] font-black bg-primary text-white rounded-full px-1 leading-tight shadow">
          YOU
        </span>
      </div>

      <div className="flex-1 min-w-0">
        <p className="text-sm font-semibold text-foreground truncate">{entry.name}</p>
        <p className="text-xs text-muted">{entry.score.toLocaleString()} points</p>
        {isUnranked && (
          <p className="text-xs text-yellow-500 mt-0.5">
            Earn {3 - entry.score} more pt{3 - entry.score !== 1 ? "s" : ""} to appear on the board
          </p>
        )}
      </div>

      <div className="text-right shrink-0">
        <p className="text-[10px] font-bold text-muted uppercase tracking-widest mb-1">Your Rank</p>
        {isUnranked ? (
          <p className="text-3xl font-black text-muted/40">—</p>
        ) : (
          <p className="text-3xl font-black text-primary">#{entry.rank}</p>
        )}
      </div>
    </div>
  );
}

// ─── Main Page ────────────────────────────────────────────────────────────────
export default function CohortLeaderboard() {
  const { slug } = useParams<{ slug: string }>();
  const navigate = useNavigate();
  const { isAuthenticated, isLoading: authLoading } = useAuth();
  const [data, setData] = useState<LeaderboardResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Auth guard
  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      navigate(`/signin?redirect=/cohort/${slug}/leaderboard`);
    }
  }, [authLoading, isAuthenticated, navigate, slug]);

  // Fetch a large page so we have enough data for the qualification check
  const fetchLeaderboard = useCallback(async () => {
    if (!slug) return;
    try {
      setIsLoading(true);
      const res = await api.getLeaderboard(slug, 1, 50);
      setData(res);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load leaderboard");
    } finally {
      setIsLoading(false);
    }
  }, [slug]);

  useEffect(() => {
    if (isAuthenticated && slug) fetchLeaderboard();
  }, [isAuthenticated, slug, fetchLeaderboard]);

  // ── Loading ──
  if (authLoading || isLoading) {
    return (
      <div className="min-h-screen bg-background flex flex-col">
        <div className="h-14 border-b border-border/50 bg-background" />
        <div className="max-w-[1000px] mx-auto w-full px-4 sm:px-6 md:px-8 py-10">
          <LoadingSkeleton />
        </div>
      </div>
    );
  }

  // ── Error ──
  if (error) {
    return (
      <div className="min-h-screen bg-background flex flex-col">
        <TopNav slug={slug!} cohortName="" />
        <div className="flex-1 flex items-center justify-center px-4">
          <div className="text-center max-w-sm mx-auto">
            <div className="w-16 h-16 rounded-2xl bg-red-500/10 border border-red-500/20 flex items-center justify-center mx-auto mb-5">
              <Trophy className="w-8 h-8 text-red-500" />
            </div>
            <h2 className="text-xl font-bold text-foreground mb-2">
              Couldn't load leaderboard
            </h2>
            <p className="text-muted text-sm mb-6">{error}</p>
            <div className="flex gap-3 justify-center">
              <button
                onClick={fetchLeaderboard}
                className="px-5 py-2.5 rounded-xl bg-primary text-white text-sm font-semibold hover:bg-primary/90 transition-colors"
              >
                Try Again
              </button>
              <Link
                to={`/cohort/${slug}/hub`}
                className="px-5 py-2.5 rounded-xl border border-border text-foreground text-sm font-semibold hover:bg-surface-2 transition-colors"
              >
                Back to Hub
              </Link>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // ── Empty ──
  if (!data || data.totalMembers === 0) {
    return (
      <div className="min-h-screen bg-background flex flex-col">
        <TopNav slug={slug!} cohortName="" />
        <div className="flex-1 flex items-center justify-center px-4 text-center">
          <div>
            <div className="w-20 h-20 rounded-2xl bg-surface-2 border border-border flex items-center justify-center mx-auto mb-6">
              <Users className="w-10 h-10 text-muted" />
            </div>
            <h2 className="text-2xl font-bold text-foreground mb-3">No learners yet</h2>
            <p className="text-muted max-w-sm mx-auto text-sm">
              This cohort's leaderboard is empty. Be the first to complete lessons!
            </p>
          </div>
        </div>
      </div>
    );
  }

  const { cohort, currentUserEntry } = data;
  const visibility = computeVisibility(data);

  return (
    <div className="min-h-screen bg-background flex flex-col">
      {/* ── Custom Nav ── */}
      <TopNav slug={slug!} cohortName={cohort.name} />

      {/* ── Page body ── */}
      <main className="flex-1 max-w-[1000px] mx-auto w-full px-4 sm:px-6 md:px-8 py-6 md:py-8">

        {/* ── Page Header ── */}
        <div className="text-center mb-10">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-yellow-500/10 border border-yellow-500/20 mb-4">
            <Trophy className="w-3.5 h-3.5 text-yellow-500" />
            <span className="text-xs font-bold text-yellow-500 uppercase tracking-widest">
              Leaderboard
            </span>
          </div>
          <h1 className="text-3xl md:text-4xl font-bold text-foreground mb-2">
            {cohort.icon && <span className="mr-2">{cohort.icon}</span>}
            {cohort.name}
          </h1>
          <p className="text-muted text-sm">
            Top performers based on consistency and accuracy.
          </p>
        </div>

        {/* ── Scoring Bar ── */}
        <div className="mb-10 bg-surface-2/30 border border-border rounded-xl p-4 flex flex-wrap justify-center gap-x-8 gap-y-2">
          <span className="flex items-center gap-2 text-sm">
            <BookOpen className="w-4 h-4 text-blue-500 shrink-0" />
            <span className="text-muted">
              Lesson Completed{" "}
              <span className="font-bold text-foreground">×10pts</span>
            </span>
          </span>
          <span className="flex items-center gap-2 text-sm">
            <Target className="w-4 h-4 text-green-500 shrink-0" />
            <span className="text-muted">
              Correct MCQ{" "}
              <span className="font-bold text-foreground">×5pts</span>
            </span>
          </span>
          <span className="flex items-center gap-2 text-sm">
            <Flame className="w-4 h-4 text-orange-500 shrink-0" />
            <span className="text-muted">
              Streak Day{" "}
              <span className="font-bold text-foreground">×3pts</span>
            </span>
          </span>
        </div>

        {/* ── Your Performance Card (always shown) ── */}
        {currentUserEntry && (
          <div className="mb-12">
            <PerformanceCard entry={currentUserEntry} totalMembers={data.totalMembers} />
          </div>
        )}

        {/* ── Leaderboard not yet active ── */}
        {!visibility.isQualified ? (
          <NoLeaderboardScreen />
        ) : (
          <>
            {/* ── Podium (top 3 qualified entries) ── */}
            {visibility.podiumEntries.length > 0 && (
              <div className="mb-16">
                <div className="flex items-end justify-center gap-2 sm:gap-4 md:gap-8 pt-10 mt-4 mb-8">
                  {visibility.podiumEntries.length >= 2 && (
                    <PodiumCard entry={visibility.podiumEntries[1]} position="second" />
                  )}
                  {visibility.podiumEntries.length >= 1 && (
                    <PodiumCard entry={visibility.podiumEntries[0]} position="first" />
                  )}
                  {visibility.podiumEntries.length >= 3 && (
                    <PodiumCard entry={visibility.podiumEntries[2]} position="third" />
                  )}
                </div>
              </div>
            )}

            {/* ── Rankings Table: ranks 4–10 (qualified only) ── */}
            {visibility.tableEntries.length > 0 && (
              <section className="mb-8">
                <h2 className="text-center text-xs font-bold text-muted uppercase tracking-[0.2em] mb-6">
                  Rankings (#4 – #10)
                </h2>

                <div className="rounded-xl border border-border overflow-hidden bg-surface-1">
                  {/* Table header */}
                  <div className="grid grid-cols-12 items-center px-4 py-3 border-b border-border bg-surface-2/60">
                    <span className="col-span-1 text-[10px] font-bold text-muted uppercase tracking-widest">
                      Rank
                    </span>
                    <span className="col-span-5 text-[10px] font-bold text-muted uppercase tracking-widest">
                      Student
                    </span>
                    <span className="hidden sm:block col-span-2 text-center text-[10px] font-bold text-muted uppercase tracking-widest">
                      Lessons
                    </span>
                    <span className="hidden sm:block col-span-2 text-center text-[10px] font-bold text-muted uppercase tracking-widest">
                      Streak
                    </span>
                    <span className="col-span-6 sm:col-span-2 text-right text-[10px] font-bold text-muted uppercase tracking-widest">
                      Points
                    </span>
                  </div>

                  {/* Rows */}
                  <div className="divide-y divide-border/50">
                    {visibility.tableEntries.map((entry) => (
                      <RankingRow key={entry.userId} entry={entry} />
                    ))}
                  </div>
                </div>

                <p className="text-xs text-muted text-center mt-3">
                  Showing Top 10 — only learners with 3+ points are ranked
                </p>
              </section>
            )}

            {/* ── Your Ranking — shown only when not in Top 10 ── */}
            {!visibility.currentUserInTop10 && currentUserEntry && (
              <section className="mb-8">
                <h2 className="text-center text-xs font-bold text-muted uppercase tracking-[0.2em] mb-4">
                  Your Ranking
                </h2>
                <MyRankingCard entry={currentUserEntry} />
              </section>
            )}
          </>
        )}
      </main>
    </div>
  );
}
