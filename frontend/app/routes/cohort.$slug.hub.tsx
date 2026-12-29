// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useEffect, useState } from "react";
import { Link, useParams, useNavigate } from "react-router";
import { useAuth } from "~/lib/auth";
import {
  api,
  type Cohort,
  type Enrollment,
  type CalendarEvent,
  type LeaderboardEntry,
} from "~/lib/api";
import { getOverallProgress, type OverallProgress } from "~/lib/roadmap";
import {
  ArrowRight,
  Loader2,
  Lock,
  PlayCircle,
  BookOpen,
  Trophy,
  Clock,
  Users,
  Bookmark,
  CalendarCheck,
} from "lucide-react";
import { CourseCalendar } from "~/components/CourseCalendar";
import { CohortPageNav } from "~/components/CohortPageNav";

export function meta() {
  return [{ title: "Course Hub — AlgoUniversity" }];
}

export default function CohortHub() {
  const { slug } = useParams<{ slug: string }>();
  const navigate = useNavigate();
  const { isAuthenticated, isLoading: authLoading } = useAuth();

  const [cohort, setCohort] = useState<Cohort | null>(null);
  const [isEnrolled, setIsEnrolled] = useState(false);
  const [calendarEvents, setCalendarEvents] = useState<CalendarEvent[]>([]);
  const [currentUserEntry, setCurrentUserEntry] =
    useState<LeaderboardEntry | null>(null);
  const [nextLessonId, setNextLessonId] = useState<number | null>(null);
  const [progress, setProgress] = useState<OverallProgress | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      navigate(`/signin?redirect=/cohort/${slug}/hub`);
    }
  }, [authLoading, isAuthenticated, navigate, slug]);

  useEffect(() => {
    if (!isAuthenticated || !slug) return;

    const load = async () => {
      try {
        const [cohortRes, enrollmentsRes] = await Promise.all([
          api.getCohortBySlug(slug),
          api.getEnrollments(),
        ]);
        setCohort(cohortRes.cohort);

        const enrolled = enrollmentsRes.enrollments.some(
          (e: Enrollment) =>
            e.cohortSlug === slug &&
            (e.status === "active" || e.status === "completed"),
        );
        setIsEnrolled(enrolled);

        if (enrolled) {
          api
            .getCalendarEvents(slug)
            .then((res) => setCalendarEvents(res.events))
            .catch(() => setCalendarEvents([]));

          api
            .getLeaderboard(slug)
            .then((res) => setCurrentUserEntry(res.currentUserEntry))
            .catch(() => setCurrentUserEntry(null));

          api
            .getContinueLearning(slug)
            .then((res) => setNextLessonId(res.nextLessonId))
            .catch(() => setNextLessonId(null));

          api
            .getCurriculum(slug)
            .then((res) => setProgress(getOverallProgress(res)))
            .catch(() => setProgress(null));
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load cohort");
      } finally {
        setIsLoading(false);
      }
    };

    load();
  }, [isAuthenticated, slug]);

  if (authLoading || isLoading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  if (error || !cohort) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-center">
          <p className="text-red-500 mb-4">{error ?? "Cohort not found."}</p>
          <Link to="/dashboard" className="text-primary underline text-sm">
            Back to Dashboard
          </Link>
        </div>
      </div>
    );
  }

  const levelBadgeColor =
    cohort.level === "Advanced"
      ? "bg-red-500/15 text-red-400"
      : cohort.level === "Intermediate"
        ? "bg-primary/15 text-primary"
        : "bg-green-500/15 text-green-400";

  return (
    <div className="min-h-screen bg-background">
      <CohortPageNav slug={slug!} cohortName={cohort.name} showPageNav={false} />

      {/* ── Breadcrumb ── */}
      <div className="max-w-5xl mx-auto px-4 sm:px-6 pt-6 pb-4">
        <div className="flex items-center gap-2 text-sm">
          <Link
            to="/dashboard"
            className="text-muted hover:text-foreground transition-colors"
          >
            Dashboard
          </Link>
          <span className="text-border">›</span>
          <span className="text-foreground font-medium truncate">
            {cohort.name}
          </span>
        </div>
      </div>

      <div className="max-w-5xl mx-auto px-4 sm:px-6 pb-16 space-y-6">
        {/* ── Hero card ── */}
        <div className="rounded-2xl border border-border bg-surface-1 px-6 sm:px-8 py-8">
          <div className="flex flex-wrap items-start justify-between gap-6">
            <div className="min-w-0">
              <div className="flex items-center gap-3 flex-wrap mb-4">
                {/* <span
                  className={`text-xs font-bold uppercase tracking-wide px-2.5 py-1 rounded-full ${levelBadgeColor}`}
                >
                  {cohort.level}
                </span> */}
                <span className="inline-flex items-center gap-1.5 text-sm text-muted">
                  <Clock className="w-4 h-4" />
                  {cohort.duration}
                </span>
                {typeof cohort.enrolledCount === "number" && (
                  <span className="inline-flex items-center gap-1.5 text-sm text-muted">
                    <Users className="w-4 h-4" />
                    {cohort.enrolledCount.toLocaleString()}+ Students
                  </span>
                )}
              </div>

              <h1 className="text-3xl sm:text-4xl font-extrabold text-foreground mb-3 leading-tight">
                {cohort.name}
              </h1>
              <p className="text-muted text-sm sm:text-base max-w-lg leading-relaxed">
                {cohort.description}
              </p>
            </div>

            {isEnrolled && (
              <Link
                to={
                  nextLessonId
                    ? `/cohort/${slug}/curriculum?lesson=${nextLessonId}`
                    : `/cohort/${slug}/curriculum`
                }
                className="shrink-0 inline-flex items-center gap-2 bg-primary hover:bg-primary/90 text-white font-semibold text-sm px-5 py-3 rounded-xl transition-colors"
              >
                Continue Learning
                <PlayCircle className="w-4 h-4" />
              </Link>
            )}
          </div>
        </div>

        {/* Not-enrolled banner */}
        {!isEnrolled && (
          <div className="flex items-start gap-3 px-4 py-3.5 rounded-xl border border-yellow-500/25 bg-yellow-500/5 text-sm">
            <Lock className="w-4 h-4 text-yellow-500 mt-0.5 shrink-0" />
            <span className="text-muted">
              You&apos;re not enrolled.{" "}
              <Link
                to={`/cohort/${slug}`}
                className="text-yellow-500 underline underline-offset-2 hover:text-yellow-400"
              >
                View plans →
              </Link>
            </span>
          </div>
        )}

        {/* ── Two-column grid: Left (Curriculum + Knowledge Base) | Right (Leaderboard + Calendar) ── */}
        <div className="grid grid-cols-1 lg:grid-cols-[1fr_380px] gap-6">
          {/* ── Left Column ── */}
          <div className="space-y-6">
            {/* Course Curriculum */}
            <section>
              {isEnrolled ? (
                <div className="rounded-2xl border border-border bg-surface-1 px-6 py-6">
                  <div className="flex items-center gap-3 mb-2">
                    <PlayCircle className="w-5 h-5 text-primary" />
                    <h3 className="font-bold text-foreground text-lg">
                      Course Curriculum
                    </h3>
                  </div>
                  <p className="text-sm text-muted mb-5">
                    Access all your video lectures, reading materials, and
                    practice problems.
                  </p>

                  {progress && progress.totalLessons > 0 && (
                    <div className="mb-5">
                      <div className="flex items-center justify-between mb-2">
                        <span className="text-sm text-muted">
                          Overall Progress
                        </span>
                        <span className="text-sm font-bold text-primary">
                          {progress.percent}%
                        </span>
                      </div>
                      <div className="w-full bg-surface-2 rounded-full h-2">
                        <div
                          className="h-full bg-primary rounded-full transition-all duration-500"
                          style={{
                            width: `${Math.min(progress.percent, 100)}%`,
                          }}
                        />
                      </div>
                    </div>
                  )}

                  <Link
                    to={`/cohort/${slug}/curriculum`}
                    className="inline-flex items-center gap-2 text-sm font-semibold text-foreground bg-surface-2 hover:bg-surface-2/70 px-4 py-2.5 rounded-lg transition-colors"
                  >
                    Browse Modules
                    <ArrowRight className="w-4 h-4" />
                  </Link>
                </div>
              ) : (
                <div className="rounded-2xl border border-border bg-surface-1 px-6 py-6 opacity-60">
                  <div className="flex items-center gap-3 mb-2">
                    <PlayCircle className="w-5 h-5 text-primary" />
                    <h3 className="font-bold text-foreground text-lg">
                      Course Curriculum
                    </h3>
                  </div>
                  <p className="text-sm text-muted mb-4">
                    Access all your video lectures, reading materials, and
                    practice problems.
                  </p>
                  <span className="inline-flex items-center gap-1.5 text-xs text-muted">
                    <Lock className="w-3.5 h-3.5" /> Enroll to unlock
                  </span>
                </div>
              )}
            </section>

            {/* 1:1 Mentorship Card */}
            <section id="mentorship">
              {isEnrolled ? (
                <div className="rounded-2xl border border-emerald-500/30 bg-surface-1 px-6 py-6">
                  <div className="flex items-start justify-between gap-4">
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-3 mb-2">
                        <CalendarCheck className="w-5 h-5 text-emerald-400" />
                        <h3 className="font-bold text-foreground text-lg">
                          1:1 Mentor Sessions
                        </h3>
                      </div>
                      <p className="text-sm text-muted mb-5">
                        Book 1:1 sessions with cohort mentors with automatic calendar invites, session notes, and feedback.
                      </p>
                      <Link
                        to={`/cohort/${slug}/mentors`}
                        className="inline-flex items-center gap-2 text-sm font-semibold text-emerald-400 border border-emerald-500/30 hover:bg-emerald-500/10 px-4 py-2.5 rounded-lg transition-colors"
                      >
                        Book a 1:1 Session
                        <ArrowRight className="w-4 h-4" />
                      </Link>
                    </div>
                    <div className="shrink-0 hidden sm:block">
                      <CalendarCheck className="w-24 h-24 text-emerald-500/10" />
                    </div>
                  </div>
                </div>
              ) : (
                <div className="rounded-2xl border border-border bg-surface-1 px-6 py-6 opacity-60">
                  <div className="flex items-center gap-3 mb-2">
                    <CalendarCheck className="w-5 h-5 text-emerald-400" />
                    <h3 className="font-bold text-foreground text-lg">
                      1:1 Mentor Sessions
                    </h3>
                  </div>
                  <p className="text-sm text-muted mb-4">
                    Book 1:1 sessions with cohort mentors with automatic calendar invites, session notes, and feedback.
                  </p>
                  <span className="inline-flex items-center gap-1.5 text-xs text-muted">
                    <Lock className="w-3.5 h-3.5" /> Enroll to unlock
                  </span>
                </div>
              )}
            </section>

            {/* Saved Lessons Card */}
            <section id="bookmarks">
              {isEnrolled ? (
                <div className="rounded-2xl border border-border bg-surface-1 px-6 py-6">
                  <div className="flex items-start justify-between gap-4">
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-3 mb-2">
                        <Bookmark className="w-5 h-5 text-primary" />
                        <h3 className="font-bold text-foreground text-lg">
                          Saved Lessons
                        </h3>
                      </div>
                      <p className="text-sm text-muted mb-5">
                        Quickly revisit lessons you've bookmarked for later.
                      </p>

                      <Link
                        to={`/cohort/${slug}/bookmarks`}
                        className="inline-flex items-center gap-2 text-sm font-semibold text-foreground bg-surface-2 hover:bg-surface-2/70 px-4 py-2.5 rounded-lg transition-colors"
                      >
                        Browse Bookmarks
                        <ArrowRight className="w-4 h-4" />
                      </Link>
                    </div>

                    <div className="shrink-0 hidden sm:block">
                      <Bookmark className="w-24 h-24 text-primary/10" />
                    </div>
                  </div>
                </div>
              ) : (
                <div className="rounded-2xl border border-border bg-surface-1 px-6 py-6 opacity-60">
                  <div className="flex items-center gap-3 mb-2">
                    <Bookmark className="w-5 h-5 text-primary" />
                    <h3 className="font-bold text-foreground text-lg">
                      Saved Lessons
                    </h3>
                  </div>
                  <p className="text-sm text-muted mb-4">
                    Quickly revisit lessons you've bookmarked for later.
                  </p>
                  <span className="inline-flex items-center gap-1.5 text-xs text-muted">
                    <Lock className="w-3.5 h-3.5" /> Enroll to unlock
                  </span>
                </div>
              )}
            </section>

            {/* Knowledge Base */}
            {cohort.hasKnowledgeBase && (
              <section>
                {isEnrolled ? (
                  <Link
                    to={`/cohort/${slug}/knowledge-base`}
                    className="group block rounded-2xl border border-violet-500/30 bg-surface-1 px-6 py-6 hover:border-violet-500/60 hover:bg-surface-2 transition-all"
                  >
                    <div className="flex items-start justify-between gap-4">
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center gap-3 mb-1">
                          <BookOpen className="w-5 h-5 text-violet-400" />
                          <h3 className="font-bold text-foreground text-lg">
                            {cohort.knowledgeBaseTitle ?? "Knowledge Base"}
                          </h3>
                        </div>
                        <p className="text-xs text-muted mb-1">
                          Articles, templates & interview prep
                        </p>
                        <p className="text-sm text-muted mb-5">
                          {cohort.knowledgeBaseDescription ||
                            "Deep dive into comprehensive articles, system design templates, and interview prep guides."}
                        </p>
                        <span className="inline-flex items-center gap-2 text-sm font-semibold text-violet-400 border border-violet-500/30 group-hover:bg-violet-500/10 px-4 py-2.5 rounded-lg transition-colors">
                          Explore Articles
                          <ArrowRight className="w-4 h-4" />
                        </span>
                      </div>
                      <div className="shrink-0 hidden sm:block">
                        <BookOpen className="w-24 h-24 text-violet-500/10" />
                      </div>
                    </div>
                  </Link>
                ) : (
                  <div className="rounded-2xl border border-border bg-surface-1 px-6 py-6 opacity-60">
                    <div className="flex items-center gap-3 mb-1">
                      <BookOpen className="w-5 h-5 text-violet-400" />
                      <h3 className="font-bold text-foreground text-lg">
                        {cohort.knowledgeBaseTitle ?? "Knowledge Base"}
                      </h3>
                    </div>
                    <p className="text-xs text-muted mb-1">
                      Articles, templates & interview prep
                    </p>
                    <p className="text-sm text-muted mb-4">
                      {cohort.knowledgeBaseDescription ||
                        "Deep dive into comprehensive articles, system design templates, and interview prep guides."}
                    </p>
                    <span className="inline-flex items-center gap-1.5 text-xs text-muted">
                      <Lock className="w-3.5 h-3.5" /> Enroll to unlock
                    </span>
                  </div>
                )}
              </section>
            )}
          </div>

          {/* ── Right Column ── */}
          <div className="space-y-6">
            {/* Leaderboard */}
            <section>
              {isEnrolled ? (
                <div className="rounded-2xl border border-yellow-500/40 bg-surface-1 px-6 py-6">
                  <div className="flex items-center gap-3 mb-4">
                    <div className="w-9 h-9 rounded-xl bg-yellow-500/15 flex items-center justify-center shrink-0">
                      <Trophy className="w-5 h-5 text-yellow-500" />
                    </div>
                    <h3 className="font-bold text-foreground text-lg">
                      Leaderboard
                    </h3>
                  </div>

                  <div className="rounded-xl bg-surface-2/60 px-4 py-3 mb-4 space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="text-sm text-muted">Your Rank</span>
                      <span className="text-sm font-bold text-foreground">
                        {currentUserEntry
                          ? `#${currentUserEntry.rank}`
                          : "Unranked"}
                      </span>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-sm text-muted">Total Points</span>
                      <span className="text-sm font-bold text-foreground">
                        {currentUserEntry
                          ? `${currentUserEntry.score.toLocaleString()} pts`
                          : "—"}
                      </span>
                    </div>
                  </div>

                  <Link
                    to={`/cohort/${slug}/leaderboard`}
                    className="block w-full text-center text-sm font-semibold text-black bg-yellow-500 hover:bg-yellow-400 px-4 py-2.5 rounded-lg transition-colors"
                  >
                    View Full Rankings
                  </Link>
                </div>
              ) : (
                <div className="rounded-2xl border border-border bg-surface-1 px-6 py-6 opacity-60">
                  <div className="flex items-center gap-3 mb-4">
                    <div className="w-9 h-9 rounded-xl bg-yellow-500/15 flex items-center justify-center shrink-0">
                      <Trophy className="w-5 h-5 text-yellow-500" />
                    </div>
                    <h3 className="font-bold text-foreground text-lg">
                      Leaderboard
                    </h3>
                  </div>
                  <span className="inline-flex items-center gap-1.5 text-xs text-muted">
                    <Lock className="w-3.5 h-3.5" /> Enroll to unlock
                  </span>
                </div>
              )}
            </section>

            {/* Calendar */}
            {isEnrolled ? (
              <section>
                <h2 className="text-xs font-semibold text-muted uppercase tracking-widest mb-4">
                  Schedule
                </h2>
                <CourseCalendar events={calendarEvents} cohortSlug={slug!} />
              </section>
            ) : (
              <section>
                <h2 className="text-xs font-semibold text-muted uppercase tracking-widest mb-4">
                  Schedule
                </h2>
                <div className="rounded-2xl border border-border bg-surface-1 px-6 py-5 opacity-60 w-full">
                  <p className="text-sm text-muted mb-3">
                    Track when new classes, notes and quizzes drop.
                  </p>
                  <span className="inline-flex items-center gap-1.5 text-xs text-muted">
                    <Lock className="w-3.5 h-3.5" /> Enroll to unlock
                  </span>
                </div>
              </section>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
