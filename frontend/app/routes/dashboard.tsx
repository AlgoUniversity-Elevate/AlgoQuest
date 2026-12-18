// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { formatDuration } from "~/lib/utils";
"use client";

import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";
import {
  Container,
  Section,
  Button,
  Card,
  CardContent,
  Badge,
} from "~/components/ui";
import {
  DashboardSkeleton,
  CourseCardsSkeleton,
} from "~/components/DashboardSkeleton";
import { useAuth } from "~/lib/auth";
import {
  api,
  type Enrollment,
  type Cohort,
  type BatchEnrollment,
  type GamificationSummary,
  type ProfileData,
} from "~/lib/api";
import { LevelProgressCard, QuestsPanel } from "~/components/gamification";
import { useRecentLessons } from "~/hooks/useRecentLessons";
import { formatRelativeTime } from "~/lib/utils";
import { Play, FileText, HelpCircle, Layers } from "lucide-react";
import { StickyHeader } from "~/components/vsl";
import {
  Clock,
  ArrowRight,
  GraduationCap,
  Search,
  Brain,
  Bot,
  Network,
  Code2,
  Database,
  BookOpen,
} from "lucide-react";

export function meta() {
  return [
    { title: "Dashboard - AlgoUniversity" },
    {
      name: "description",
      content: "View your enrolled courses and track your progress.",
    },
  ];
}

type ProgressInfo = {
  progressPercent: number;
  lessonsCompleted: number;
  totalLessons: number;
  remainingDuration: number;
};

const getCohortIcon = (name: string) => {
  const lower = name.toLowerCase();

  if (lower.includes("system design")) {
    return <Network className="h-6 w-6 text-red-500" />;
  }

  if (lower.includes("ai engineer")) {
    return <Brain className="h-6 w-6 text-red-500" />;
  }

  if (lower.includes("ai development")) {
    return <Bot className="h-6 w-6 text-red-500" />;
  }

  if (lower.includes("backend")) {
    return <Database className="h-6 w-6 text-red-500" />;
  }

  if (lower.includes("dsa")) {
    return <Code2 className="h-6 w-6 text-red-500" />;
  }

  return <BookOpen className="h-6 w-6 text-red-500" />;
};

export default function Dashboard() {
  const { user, isAuthenticated, isLoading: authLoading } = useAuth();
  const navigate = useNavigate();
  const { recentLessons } = useRecentLessons();

  const [enrollments, setEnrollments] = useState<Enrollment[]>([]);
  const [cohorts, setCohorts] = useState<Cohort[]>([]);
  const [batches, setBatches] = useState<BatchEnrollment[]>([]);
  const [gamificationSummary, setGamificationSummary] =
    useState<GamificationSummary | null>(null);
  const [progressMap, setProgressMap] = useState<Record<string, ProgressInfo>>(
    {},
  );
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Redirect to signin if not authenticated
  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      navigate("/signin?redirect=/dashboard");
    }
  }, [authLoading, isAuthenticated, navigate]);

  // Fetch enrollments and cohorts
  useEffect(() => {
    const fetchData = async () => {
      if (!isAuthenticated) return;

      try {
        const [
          enrollmentsResponse,
          cohortsResponse,
          batchesResponse,
          profileData,
          summaryData,
        ] = await Promise.all([
          api.getEnrollments(),
          api.getCohorts(),
          api.getMyBatches(),
          api.fetchProfile().catch(() => null),
          api.getGamificationSummary().catch(() => null),
        ]);
        setEnrollments(enrollmentsResponse.enrollments);
        setCohorts(cohortsResponse.cohorts);
        setBatches(batchesResponse);
        setGamificationSummary(summaryData);
        if (profileData) {
          // Index by BOTH cohortSlug and cohortId, since the two endpoints
          // (getEnrollments vs fetchProfile) may not key on the same field.
          // This avoids a silent lookup miss if the identifiers differ.
          const map: Record<string, ProgressInfo> = {};
          profileData.enrollments.forEach((e) => {
            const info: ProgressInfo = {
              progressPercent: e.progressPercent ?? 0,
              lessonsCompleted: e.lessonsCompleted ?? 0,
              totalLessons: e.totalLessons ?? 0,
              remainingDuration: e.remainingDuration ?? 0,
            };
            if (e.cohortSlug) map[e.cohortSlug] = info;
            if ((e as { cohortId?: string }).cohortId) {
              map[(e as { cohortId?: string }).cohortId as string] = info;
            }
          });
          setProgressMap(map);

          if (
            process.env.NODE_ENV !== "production" &&
            profileData.enrollments.length === 0
          ) {
            console.warn(
              "[Dashboard] fetchProfile() returned no enrollments — progress bars will be empty.",
            );
          }
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load data");
      } finally {
        setIsLoading(false);
      }
    };

    if (isAuthenticated) {
      fetchData();
    }
  }, [isAuthenticated]);

  // Show skeleton while checking auth
  if (authLoading) {
    return <DashboardSkeleton />;
  }

  // Don't render if not authenticated (will redirect)
  if (!isAuthenticated) {
    return null;
  }

  // Get cohort details and batch info for enrolled courses
  const enrolledCohorts = enrollments.map((enrollment) => {
    const cohort = cohorts.find((c) => c.id === enrollment.cohortId);
    const batch =
      batches.find((b) => b.cohort.id === enrollment.cohortId) ?? null;
    return { enrollment, cohort, batch };
  });

  return (
    <div className="min-h-screen bg-background">
      {/* Sticky Header — same as landing page, includes UserMenu */}
      <StickyHeader alwaysVisible urgencyText="" />

      {/* Dashboard Content */}
      <Section padding="lg" className="pt-16">
        <Container>
          {/* Welcome Section */}
          <div className="mb-8">
            <h1 className="text-3xl font-bold text-foreground mb-2">
              Welcome back, {user?.name?.split(" ")[0]}!
            </h1>
            <p className="text-muted">
              Track your progress and continue learning.
            </p>
          </div>

          {/* Stats Cards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
            <Card>
              <CardContent className="p-6">
                <div className="flex items-center gap-4">
                  <div className="p-3 rounded-xl bg-primary/10">
                    <BookOpen className="w-6 h-6 text-primary" />
                  </div>
                  <div>
                    <p className="text-2xl font-bold text-foreground">
                      {enrollments.length}
                    </p>
                    <p className="text-sm text-muted">Enrolled Courses</p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardContent className="p-6">
                <div className="flex items-center gap-4">
                  <div className="p-3 rounded-xl bg-green-500/10">
                    <GraduationCap className="w-6 h-6 text-green-500" />
                  </div>
                  <div>
                    <p className="text-2xl font-bold text-foreground">
                      {
                        enrollments.filter((e) => e.status === "completed")
                          .length
                      }
                    </p>
                    <p className="text-sm text-muted">Completed</p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardContent className="p-6">
                <div className="flex items-center gap-4">
                  <div className="p-3 rounded-xl bg-blue-500/10">
                    <Clock className="w-6 h-6 text-blue-500" />
                  </div>
                  <div>
                    <p className="text-2xl font-bold text-foreground">
                      {enrollments.filter((e) => e.status === "active").length}
                    </p>
                    <p className="text-sm text-muted">In Progress</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Gamification Progress & Quests */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-10">
            <div className="lg:col-span-1">
              {gamificationSummary && (
                <LevelProgressCard
                  gamification={gamificationSummary.gamification}
                  currentStreak={gamificationSummary.streak.currentStreak}
                />
              )}
            </div>
            <div className="lg:col-span-2">
              <QuestsPanel
                onRewardClaimed={() => {
                  api.getGamificationSummary().then(setGamificationSummary).catch(() => {});
                }}
              />
            </div>
          </div>

          {/* Enrolled Courses */}
          <div className="mb-12">
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-2xl font-bold text-foreground">
                My Courses
              </h2>
              <Link to="/#cohorts">
                <Button variant="ghost" className="hidden sm:flex gap-2 text-muted-foreground hover:text-foreground">
                  Browse More
                  <ArrowRight className="w-4 h-4" />
                </Button>
              </Link>
            </div>

            {isLoading ? (
              <CourseCardsSkeleton />
            ) : error ? (
              <Card>
                <CardContent className="p-8 text-center">
                  <p className="text-red-500 mb-4">{error}</p>
                  <Button onClick={() => window.location.reload()}>
                    Try Again
                  </Button>
                </CardContent>
              </Card>
            ) : enrolledCohorts.length === 0 ? (
              <Card>
                <CardContent className="p-8 text-center">
                  <div className="w-16 h-16 rounded-full bg-surface-2 flex items-center justify-center mx-auto mb-4">
                    <Search className="w-8 h-8 text-muted" />
                  </div>
                  <h3 className="text-lg font-semibold text-foreground mb-2">
                    No courses yet
                  </h3>
                  <p className="text-muted mb-6">
                    You haven't enrolled in any courses yet. Explore our cohorts
                    and start your learning journey!
                  </p>
                  <Link to="/#cohorts">
                    <Button className="gap-2">
                      Explore Courses
                      <ArrowRight className="w-4 h-4" />
                    </Button>
                  </Link>
                </CardContent>
              </Card>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {enrolledCohorts.map(({ enrollment, cohort, batch }) => {
                  const joinedDate = new Date(
                    enrollment.enrolledAt,
                  ).toLocaleDateString("en-US", {
                    month: "short",
                    day: "numeric",
                    year: "numeric",
                  });
                  // Look up by slug first, then fall back to cohortId — guards
                  // against the two endpoints keying enrollments differently.
                  const progress =
                    progressMap[enrollment.cohortSlug] ??
                    progressMap[enrollment.cohortId];
                  const hasProgress = !!progress && progress.totalLessons > 0;
                  {
                    /* Batch info */
                  }
                  const statusLabel =
                    enrollment.status === "active"
                      ? "In Progress"
                      : enrollment.status === "completed"
                        ? "Completed"
                        : enrollment.status;
                  const statusColor =
                    enrollment.status === "completed"
                      ? "text-green-500"
                      : enrollment.status === "active"
                        ? "text-primary"
                        : "text-muted";

                  return (
                    <Card key={enrollment.id}>
                      <CardContent className="p-5">
                        {/* Top row: icon tile, title block, batch pill */}
                        <div className="flex items-start justify-between gap-4">
                          <div className="flex items-start gap-4 min-w-0">
                            {/* Icon tile */}
                            <div className="w-14 h-14 rounded-xl bg-gradient-to-br from-red-500/10 to-red-500/5 border border-red-500/20 flex items-center justify-center shrink-0">
  {getCohortIcon(cohort?.name || "")}
</div>

                            {/* Title + description */}
                            <div className="min-w-0">
                              <div className="flex items-center gap-2 flex-wrap">
                                <h3 className="text-lg font-bold text-foreground">
                                  {cohort?.name || "Course"}
                                </h3>
                                <span
                                  className={`text-xs font-medium ${statusColor}`}
                                >
                                  {statusLabel}
                                </span>
                              </div>
                              <p className="text-sm text-muted mt-0.5">
                                {cohort?.description || "Course description"}
                              </p>
                            </div>
                          </div>

                          {/* Batch pill */}
                          <div className="shrink-0">
                            {batch ? (
                              <Badge
                                variant="default"
                                className="text-xs px-2 py-0.5"
                              >
                                {batch.name}
                              </Badge>
                            ) : (
                              <span className="text-xs text-muted whitespace-nowrap">
                                No batch assigned
                              </span>
                            )}
                          </div>
                        </div>

                        {/* Divider */}
                        <div className="border-t border-border/50 mt-4 mb-4" />

                        {/* Joined date + progress */}
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-sm text-muted">
                            Joined {joinedDate}
                          </span>
                          {hasProgress && (
                            <span className="text-sm font-semibold text-primary tabular-nums">
                              {Math.round(progress.progressPercent)}% Complete
                            </span>
                          )}
                        </div>
                        {hasProgress && (
                          <>
                            <div className="w-full bg-surface-2 rounded-full h-2 mb-2">
                              <div
                                className="h-full bg-primary rounded-full transition-all duration-500"
                                style={{
                                  width: `${Math.min(progress.progressPercent, 100)}%`,
                                }}
                              />
                            </div>
                            {progress.remainingDuration > 0 && (
                              <div className="text-xs text-muted text-right mb-4">
                                <Clock className="w-3 h-3 inline mr-1" />
                                Estimated Time Left: {formatDuration(progress.remainingDuration)}
                              </div>
                            )}
                          </>
                        )}

                        {/* Full-width button */}
                        <Link
                          to={`/cohort/${enrollment.cohortSlug}/hub`}
                          className="block w-full"
                        >
                          <Button className="w-full gap-1">
                            Go to Course
                            <ArrowRight className="w-3 h-3" />
                          </Button>
                        </Link>
                      </CardContent>
                    </Card>
                  );
                })}
              </div>
            )}
          </div>

          {/* Recently Viewed Lessons */}
          {recentLessons.length > 0 && (
            <div className="mt-8 mb-12">
              <div className="flex items-center gap-2 mb-6">
                <Clock className="w-5 h-5 text-primary" />
                <h2 className="text-xl font-bold text-foreground">
                  Recently Viewed
                </h2>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-4">
                {recentLessons.slice(0, 5).map((lesson, idx) => (
                  <Link key={`${lesson.lessonId}-${idx}`} to={lesson.lessonUrl} className="block group">
                    <Card className="h-full hover:border-primary/50 transition-colors flex flex-col">
                      <CardContent className="p-4 flex flex-col h-full">
                        <div className="flex items-start gap-3 mb-3 flex-1">
                          <div className="w-10 h-10 rounded-lg bg-primary/10 border border-primary/20 flex items-center justify-center shrink-0 group-hover:bg-primary/20 transition-colors">
                            {lesson.type === 'video' ? <Play className="w-5 h-5 text-primary" /> : 
                             lesson.type === 'notes' ? <FileText className="w-5 h-5 text-primary" /> :
                             lesson.type === 'mcq' ? <HelpCircle className="w-5 h-5 text-primary" /> :
                             <Layers className="w-5 h-5 text-primary" />}
                          </div>
                          <div className="min-w-0">
                            <h3 className="text-sm font-bold text-foreground line-clamp-2 leading-tight group-hover:text-primary transition-colors">
                              {lesson.lessonTitle}
                            </h3>
                            <p className="text-xs text-muted mt-1 truncate">
                              {lesson.cohortName}
                            </p>
                          </div>
                        </div>
                        <div className="flex items-center justify-between mt-auto pt-3 border-t border-border/50">
                          <span className="text-[10px] font-bold text-primary uppercase tracking-wider bg-primary/10 px-2 py-0.5 rounded-full">
                            {formatRelativeTime(lesson.viewedAt)}
                          </span>
                          <div className="flex items-center gap-1 text-xs font-semibold text-foreground group-hover:text-primary transition-colors">
                            Resume <ArrowRight className="w-3 h-3 group-hover:translate-x-0.5 transition-transform" />
                          </div>
                        </div>
                      </CardContent>
                    </Card>
                  </Link>
                ))}
              </div>
            </div>
          )}


        </Container>
      </Section>
    </div>
  );
}
