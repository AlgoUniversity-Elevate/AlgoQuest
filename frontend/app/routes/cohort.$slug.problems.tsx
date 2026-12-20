// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router";
import {
  ArrowRight,
  CalendarClock,
  CheckCircle2,
  Code2,
  Filter,
  Layers,
  Loader2,
  Search,
  Trophy,
} from "lucide-react";
import { useAuth } from "~/lib/auth";
import {
  api,
  type ProblemListResponse,
  type ProblemSummaryItem,
} from "~/lib/api";
import { CohortPageNav } from "~/components/CohortPageNav";
import { DifficultyBadge, SolveStatusIcon } from "~/components/problems/Badges";
import { DIFFICULTY_META } from "~/lib/problems";

export function meta() {
  return [{ title: "Coding Problems — AlgoUniversity" }];
}

function ProgressCard({
  label,
  solved,
  total,
  barColor,
}: {
  label: string;
  solved: number;
  total: number;
  barColor: string;
}) {
  const pct = total > 0 ? Math.round((solved / total) * 100) : 0;
  return (
    <div className="rounded-xl border border-border bg-surface-1 p-4">
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs font-semibold uppercase tracking-wider text-muted">
          {label}
        </span>
        <span className="text-sm font-bold text-foreground tabular-nums">
          {solved}
          <span className="text-muted font-normal">/{total}</span>
        </span>
      </div>
      <div className="w-full h-1.5 rounded-full bg-surface-3 overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-300 ${barColor}`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}

export default function CohortProblemsPage() {
  const { slug } = useParams<{ slug: string }>();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const { isAuthenticated, isLoading: authLoading } = useAuth();

  const [data, setData] = useState<ProblemListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState(searchParams.get("search") || "");
  const difficulty = searchParams.get("difficulty") || "";
  const statusFilter = searchParams.get("status") || "";
  const tag = searchParams.get("tag") || "";
  const sheet = searchParams.get("sheet") || "";

  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      navigate(`/signin?redirect=/cohort/${slug}/problems`);
    }
  }, [authLoading, isAuthenticated, navigate, slug]);

  const updateFilter = useCallback(
    (key: string, value: string) => {
      const next = new URLSearchParams(searchParams);
      if (value) next.set(key, value);
      else next.delete(key);
      setSearchParams(next, { replace: true });
    },
    [searchParams, setSearchParams]
  );

  useEffect(() => {
    if (!isAuthenticated || !slug) return;
    let cancelled = false;
    setLoading(true);
    setError(null);

    api
      .getProblems(slug, {
        difficulty: difficulty || undefined,
        status: statusFilter || undefined,
        tag: tag || undefined,
        sheet: sheet || undefined,
        search: searchParams.get("search") || undefined,
      })
      .then((res) => {
        if (!cancelled) setData(res);
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Failed to load coding problems.");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [isAuthenticated, slug, difficulty, statusFilter, tag, sheet, searchParams]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    updateFilter("search", search.trim());
  };

  if (authLoading || (loading && !data)) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="min-h-screen bg-background">
        <CohortPageNav slug={slug!} cohortName="" activeTab="problems" />
        <div className="max-w-3xl mx-auto px-4 py-16 text-center">
          <Code2 className="w-10 h-10 text-muted mx-auto mb-3" />
          <h1 className="text-xl font-bold text-foreground mb-2">
            Couldn&apos;t load coding problems
          </h1>
          <p className="text-sm text-muted mb-6">{error ?? "Something went wrong."}</p>
          <Link
            to={`/cohort/${slug}/hub`}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-primary text-white text-sm font-semibold hover:bg-primary/90 transition-colors"
          >
            Back to Hub
          </Link>
        </div>
      </div>
    );
  }

  const { cohort, problems, sheets, tags, summary } = data;
  const hasFilters = Boolean(difficulty || statusFilter || tag || sheet || searchParams.get("search"));

  return (
    <div className="min-h-screen bg-background">
      <CohortPageNav slug={slug!} cohortName={cohort.name} activeTab="problems" />

      <main className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-6">
        {/* Header */}
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex items-center gap-2.5 mb-2">
              <div className="w-9 h-9 rounded-xl bg-primary/15 flex items-center justify-center">
                <Code2 className="w-5 h-5 text-primary" />
              </div>
              <h1 className="text-2xl sm:text-3xl font-extrabold text-foreground">
                Coding Problems
              </h1>
            </div>
            <p className="text-sm text-muted max-w-2xl">
              Practice auto-graded problems tied to your cohort. Solve problems to unlock editorials and earn leaderboard points.
            </p>
          </div>
          <Link
            to={`/cohort/${slug}/leaderboard`}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg border border-border bg-surface-1 hover:bg-surface-2 text-sm font-medium text-foreground transition-colors"
          >
            <Trophy className="w-4 h-4 text-yellow-500" />
            Leaderboard
          </Link>
        </div>

        {/* Summary progress cards */}
        <section className="grid grid-cols-2 lg:grid-cols-4 gap-3" aria-label="Problem progress">
          <ProgressCard
            label="Total Solved"
            solved={summary.solved}
            total={summary.total}
            barColor="bg-primary"
          />
          <ProgressCard
            label="Easy"
            solved={summary.easy.solved}
            total={summary.easy.total}
            barColor={DIFFICULTY_META.easy.barColor}
          />
          <ProgressCard
            label="Medium"
            solved={summary.medium.solved}
            total={summary.medium.total}
            barColor={DIFFICULTY_META.medium.barColor}
          />
          <ProgressCard
            label="Hard"
            solved={summary.hard.solved}
            total={summary.hard.total}
            barColor={DIFFICULTY_META.hard.barColor}
          />
        </section>

        {/* Per-cohort problem sheets */}
        {sheets.length > 0 && (
          <section aria-label="Problem sheets">
            <div className="flex items-center gap-2 mb-3">
              <Layers className="w-4 h-4 text-primary" />
              <h2 className="text-sm font-semibold text-foreground">Problem Sheets</h2>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {sheets.map((s) => {
                const active = sheet === s.slug;
                const pct = s.problemCount > 0 ? Math.round((s.solvedCount / s.problemCount) * 100) : 0;
                return (
                  <button
                    key={s.id}
                    type="button"
                    onClick={() => updateFilter("sheet", active ? "" : s.slug)}
                    className={`text-left rounded-xl border p-4 transition-all ${
                      active
                        ? "border-primary bg-primary/5 ring-1 ring-primary/30"
                        : "border-border bg-surface-1 hover:border-primary/40 hover:bg-surface-2"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2 mb-1">
                      <span className="font-semibold text-sm text-foreground">{s.title}</span>
                      <span className="text-xs font-semibold text-primary tabular-nums shrink-0">
                        {s.solvedCount}/{s.problemCount}
                      </span>
                    </div>
                    {s.description && (
                      <p className="text-xs text-muted line-clamp-2 mb-2.5">{s.description}</p>
                    )}
                    <div className="w-full h-1.5 rounded-full bg-surface-3 overflow-hidden mb-2">
                      <div
                        className="h-full rounded-full bg-primary transition-all"
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                    {s.dueAt && (
                      <p className="inline-flex items-center gap-1 text-[11px] text-amber-400">
                        <CalendarClock className="w-3 h-3" />
                        Due {new Date(s.dueAt).toLocaleDateString()}
                      </p>
                    )}
                  </button>
                );
              })}
            </div>
          </section>
        )}

        {/* Filter bar */}
        <section className="rounded-xl border border-border bg-surface-1 p-3 sm:p-4">
          <div className="flex flex-wrap items-center gap-3">
            <form onSubmit={handleSearchSubmit} className="relative flex-1 min-w-[200px]">
              <Search className="w-4 h-4 text-muted absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input
                type="search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search title or tag..."
                aria-label="Search coding problems"
                className="w-full pl-9 pr-3 py-2 rounded-lg bg-surface-2 border border-border text-sm text-foreground placeholder:text-muted focus:outline-none focus:ring-2 focus:ring-primary/40"
              />
            </form>

            <select
              value={difficulty}
              onChange={(e) => updateFilter("difficulty", e.target.value)}
              aria-label="Filter by difficulty"
              className="px-3 py-2 rounded-lg bg-surface-2 border border-border text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/40"
            >
              <option value="">All difficulties</option>
              <option value="easy">Easy</option>
              <option value="medium">Medium</option>
              <option value="hard">Hard</option>
            </select>

            <select
              value={statusFilter}
              onChange={(e) => updateFilter("status", e.target.value)}
              aria-label="Filter by status"
              className="px-3 py-2 rounded-lg bg-surface-2 border border-border text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/40"
            >
              <option value="">All statuses</option>
              <option value="solved">Solved</option>
              <option value="attempted">Attempted</option>
              <option value="unsolved">Unsolved</option>
            </select>

            {tags.length > 0 && (
              <select
                value={tag}
                onChange={(e) => updateFilter("tag", e.target.value)}
                aria-label="Filter by tag"
                className="px-3 py-2 rounded-lg bg-surface-2 border border-border text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/40"
              >
                <option value="">All tags</option>
                {tags.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            )}

            {hasFilters && (
              <button
                type="button"
                onClick={() => {
                  setSearch("");
                  setSearchParams(new URLSearchParams(), { replace: true });
                }}
                className="text-xs font-medium text-primary hover:underline px-2 py-1"
              >
                Reset
              </button>
            )}
          </div>
        </section>

        {/* Problem table */}
        <section className="rounded-xl border border-border bg-surface-1 overflow-hidden">
          {problems.length === 0 ? (
            <div className="py-14 px-6 text-center">
              <Filter className="w-8 h-8 text-muted mx-auto mb-3 opacity-60" />
              <p className="text-sm font-medium text-foreground mb-1">
                No coding problems found
              </p>
              <p className="text-xs text-muted">
                {hasFilters
                  ? "Try clearing some filters to see more problems."
                  : "Problems for this cohort will appear here once published."}
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="border-b border-border bg-surface-2/50 text-xs font-semibold uppercase tracking-wider text-muted">
                    <th className="py-3 px-4 w-12">Status</th>
                    <th className="py-3 px-4">Problem</th>
                    <th className="py-3 px-4">Difficulty</th>
                    <th className="py-3 px-4 hidden md:table-cell">Tags</th>
                    <th className="py-3 px-4 text-right hidden sm:table-cell">Acceptance</th>
                    <th className="py-3 px-4 text-right">Points</th>
                    <th className="py-3 px-4 w-12" aria-label="Action" />
                  </tr>
                </thead>
                <tbody className="divide-y divide-border text-sm">
                  {problems.map((p: ProblemSummaryItem) => (
                    <tr
                      key={p.id}
                      className="hover:bg-surface-2/60 transition-colors group"
                    >
                      <td className="py-3.5 px-4">
                        <SolveStatusIcon status={p.status} />
                      </td>
                      <td className="py-3.5 px-4">
                        <Link
                          to={`/cohort/${slug}/problems/${p.slug}`}
                          className="font-semibold text-foreground group-hover:text-primary transition-colors"
                        >
                          {p.title}
                        </Link>
                        {p.lessonTitle && (
                          <p className="text-xs text-muted mt-0.5 truncate max-w-xs">
                            Lesson: {p.lessonTitle}
                          </p>
                        )}
                      </td>
                      <td className="py-3.5 px-4">
                        <DifficultyBadge difficulty={p.difficulty} />
                      </td>
                      <td className="py-3.5 px-4 hidden md:table-cell">
                        <div className="flex flex-wrap gap-1.5">
                          {p.tags.slice(0, 3).map((t) => (
                            <button
                              key={t}
                              type="button"
                              onClick={() => updateFilter("tag", t)}
                              className="px-2 py-0.5 rounded bg-surface-3 text-[11px] text-muted hover:text-foreground transition-colors"
                            >
                              {t}
                            </button>
                          ))}
                        </div>
                      </td>
                      <td className="py-3.5 px-4 text-right text-muted tabular-nums hidden sm:table-cell">
                        {p.acceptanceRate !== null ? `${p.acceptanceRate}%` : "—"}
                      </td>
                      <td className="py-3.5 px-4 text-right font-semibold text-foreground tabular-nums">
                        +{p.points}
                      </td>
                      <td className="py-3.5 px-4 text-right">
                        <Link
                          to={`/cohort/${slug}/problems/${p.slug}`}
                          aria-label={`Solve ${p.title}`}
                          className="inline-flex items-center justify-center w-8 h-8 rounded-lg text-muted group-hover:text-primary group-hover:bg-primary/10 transition-colors"
                        >
                          {p.status === "solved" ? (
                            <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                          ) : (
                            <ArrowRight className="w-4 h-4" />
                          )}
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
