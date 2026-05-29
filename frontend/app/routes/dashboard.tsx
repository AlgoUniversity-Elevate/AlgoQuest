"use client";

import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";
import { Container, Section, Button, Card, CardContent, Badge } from "~/components/ui";
import { useAuth } from "~/lib/auth";
import { api, type Enrollment, type Cohort, type BatchEnrollment } from "~/lib/api";
import {
  BookOpen,
  Clock,
  ArrowRight,
  GraduationCap,
  Loader2,
  Search,
} from "lucide-react";

export function meta() {
  return [
    { title: "Dashboard | AlgoUniversity" },
    { name: "description", content: "View your enrolled courses and track your progress." },
  ];
}

export default function Dashboard() {
  const { user, isAuthenticated, isLoading: authLoading } = useAuth();
  const navigate = useNavigate();
  const [enrollments, setEnrollments] = useState<Enrollment[]>([]);
  const [cohorts, setCohorts] = useState<Cohort[]>([]);
  const [batches, setBatches] = useState<BatchEnrollment[]>([]);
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
        const [enrollmentsResponse, cohortsResponse, batchesResponse] = await Promise.all([
          api.getEnrollments(),
          api.getCohorts(),
          api.getMyBatches(),
        ]);
        setEnrollments(enrollmentsResponse.enrollments);
        setCohorts(cohortsResponse.cohorts);
        setBatches(batchesResponse);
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

  // Show loading while checking auth
  if (authLoading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  // Don't render if not authenticated (will redirect)
  if (!isAuthenticated) {
    return null;
  }

  // Get cohort details and batch info for enrolled courses
  const enrolledCohorts = enrollments.map((enrollment) => {
    const cohort = cohorts.find((c) => c.id === enrollment.cohortId);
    const batch = batches.find((b) => b.cohort.id === enrollment.cohortId) ?? null;
    return { enrollment, cohort, batch };
  });

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <div className="bg-surface-1 border-b border-border">
        <Container>
          <div className="py-6">
            <Link to="/">
              <img src="/AlgoU_yc_white.png" alt="AlgoUniversity" className="h-8" />
            </Link>
          </div>
        </Container>
      </div>

      {/* Dashboard Content */}
      <Section padding="lg">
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
                      {enrollments.filter((e) => e.status === "completed").length}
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

          {/* Enrolled Courses */}
          <div>
            <h2 className="text-xl font-semibold text-foreground mb-4">
              Your Courses
            </h2>

            {isLoading ? (
              <div className="flex items-center justify-center py-12">
                <Loader2 className="w-6 h-6 animate-spin text-primary" />
              </div>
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
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {enrolledCohorts.map(({ enrollment, cohort, batch }) => (
                  <Card key={enrollment.id} className="overflow-hidden">
                    {/* Course Banner */}
                    <div className="relative h-28 overflow-hidden">
                      {cohort?.image ? (
                        <img
                          src={cohort.image}
                          alt={cohort.name}
                          className="w-full h-full object-cover"
                        />
                      ) : (
                        <div className={`h-full bg-gradient-to-r ${cohort?.color || "from-primary to-primary"}`} />
                      )}
                      <div className="absolute inset-0 bg-black/40" />
                      <div className="absolute inset-0 flex items-end justify-between p-3">
                        <span className="text-2xl">{cohort?.icon || "📚"}</span>
                        <Badge
                          variant={
                            enrollment.status === "active"
                              ? "primary"
                              : enrollment.status === "completed"
                              ? "success"
                              : "default"
                          }
                          className="bg-white/20 text-white border-0"
                        >
                          {enrollment.status === "active"
                            ? "In Progress"
                            : enrollment.status === "completed"
                            ? "Completed"
                            : enrollment.status}
                        </Badge>
                      </div>
                    </div>

                    <CardContent className="p-5">
                      <h3 className="text-lg font-semibold text-foreground mb-1">
                        {cohort?.name || "Course"}
                      </h3>

                      {/* Batch info */}
                      {batch ? (
                        <div className="flex items-center gap-2 mb-3">
                          <Badge variant="default" className="text-xs px-2 py-0.5">
                            {batch.name}
                          </Badge>
                          {batch.startDate && (
                            <span className="text-xs text-muted">
                              starts {new Date(batch.startDate).toLocaleDateString()}
                            </span>
                          )}
                        </div>
                      ) : (
                        <p className="text-xs text-muted mb-3">Batch not yet assigned</p>
                      )}

                      <p className="text-sm text-muted mb-4 line-clamp-2">
                        {cohort?.description || "Course description"}
                      </p>

                      <div className="flex items-center justify-between">
                        <span className="text-xs text-muted">
                          Enrolled{" "}
                          {new Date(enrollment.enrolledAt).toLocaleDateString()}
                        </span>
                        <Link to={`/cohort/${enrollment.cohortSlug}/hub`}>
                          <Button size="sm" className="gap-1">
                            Go to Course
                            <ArrowRight className="w-3 h-3" />
                          </Button>
                        </Link>
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}
          </div>

          {/* Browse More Courses */}
          {enrolledCohorts.length > 0 && (
            <div className="mt-8 text-center">
              <Link to="/#cohorts">
                <Button variant="outline" className="gap-2">
                  Browse More Courses
                  <ArrowRight className="w-4 h-4" />
                </Button>
              </Link>
            </div>
          )}
        </Container>
      </Section>
    </div>
  );
}
