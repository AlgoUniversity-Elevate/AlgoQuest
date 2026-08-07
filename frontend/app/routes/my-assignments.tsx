import { useEffect, useState, useMemo } from "react";
import { Link, useNavigate } from "react-router";
import { useAuth } from "~/lib/auth";
import { api, type CurriculumAssignment } from "~/lib/api";
import { Container, Section, Card, CardContent } from "~/components/ui";
import { StickyHeader } from "~/components/vsl";
import { format, isPast, formatDistanceToNow } from "date-fns";
import {
  ArrowLeft,
  Clock,
  CheckCircle,
  AlertCircle,
  PenLine,
  FileText,
  BookOpen,
  Hourglass,
} from "lucide-react";

export function meta() {
  return [
    { title: "My Assignments - AlgoUniversity" },
    { name: "description", content: "View all your assignments across cohorts." },
  ];
}

type AssignmentWithCohort = CurriculumAssignment & { cohortSlug: string };

// ── Skeletons — same recipe as DashboardSkeleton.tsx (SkeletonBox: rounded
// bg-zinc-800 animate-pulse), composed for this page's own card shapes. ──
function SkeletonBox({ className }: { className?: string }) {
  return <div className={`rounded bg-zinc-800 animate-pulse ${className ?? ""}`} />;
}

function SummaryCardSkeleton() {
  return (
    <Card>
      <CardContent className="p-6">
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-zinc-800 animate-pulse shrink-0" />
          <div className="flex-1 min-w-0">
            <SkeletonBox className="h-8 w-10 mb-1" />
            <SkeletonBox className="h-4 w-20" />
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

function AssignmentCardSkeleton() {
  return (
    <Card>
      <CardContent className="p-5 flex flex-col md:flex-row gap-4 justify-between items-start md:items-center">
        <div className="flex gap-4 flex-1 min-w-0">
          <div className="w-12 h-12 rounded-xl bg-zinc-800 animate-pulse shrink-0" />
          <div className="flex-1 min-w-0">
            <SkeletonBox className="h-5 w-2/3 mb-2" />
            <SkeletonBox className="h-4 w-1/3 mb-2" />
            <SkeletonBox className="h-4 w-1/2" />
          </div>
        </div>
        <SkeletonBox className="h-9 w-full md:w-32 rounded-lg" />
      </CardContent>
    </Card>
  );
}

// ── Status chip — same colors/icons/labels as AssignmentContent.tsx's
// StatusIcon/StatusLabel, so the chip reads identically wherever it appears
// across the feature (mentor dashboard, this page, the assignment view). ──
function StatusChip({ assignment }: { assignment: AssignmentWithCohort }) {
  const isOverdueUnsubmitted =
    assignment.status === "NOT_SUBMITTED" && isPast(new Date(assignment.dueDate));

  if (assignment.status === "GRADED") {
    return (
      <span className="inline-flex items-center gap-1.5 text-xs font-medium px-2 py-0.5 rounded-full bg-green-500/10 text-green-500">
        <CheckCircle className="w-3.5 h-3.5" /> Graded
      </span>
    );
  }
  if (assignment.status === "LATE") {
    return (
      <span className="inline-flex items-center gap-1.5 text-xs font-medium px-2 py-0.5 rounded-full bg-yellow-500/10 text-yellow-500">
        <AlertCircle className="w-3.5 h-3.5" /> Submitted Late
      </span>
    );
  }
  if (assignment.status === "SUBMITTED") {
    return (
      <span className="inline-flex items-center gap-1.5 text-xs font-medium px-2 py-0.5 rounded-full bg-primary/10 text-primary">
        <CheckCircle className="w-3.5 h-3.5" /> Submitted
      </span>
    );
  }
  if (isOverdueUnsubmitted) {
    return (
      <span className="inline-flex items-center gap-1.5 text-xs font-medium px-2 py-0.5 rounded-full bg-red-500/10 text-red-500">
        <AlertCircle className="w-3.5 h-3.5" /> Overdue
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 text-xs font-medium px-2 py-0.5 rounded-full bg-surface-2 text-muted">
      <Clock className="w-3.5 h-3.5" /> Pending
    </span>
  );
}

// The backend collapses a graded-but-late submission's status straight to
// "GRADED" (see AssignmentSubmissionSerializer.get_status), which would
// otherwise hide the fact it was late once graded. Recomputed independently
// from the raw attempt timestamp so the late indicator survives grading —
// shown alongside StatusChip, not instead of it.
function wasSubmittedLate(assignment: AssignmentWithCohort): boolean {
  const submittedAt = assignment.mySubmission?.latestAttempt?.submittedAt;
  if (!submittedAt) return false;
  return new Date(submittedAt) > new Date(assignment.dueDate);
}

function LateIndicator({ assignment }: { assignment: AssignmentWithCohort }) {
  if (assignment.status !== "GRADED" || !wasSubmittedLate(assignment)) return null;
  return (
    <span className="inline-flex items-center gap-1.5 text-xs font-medium px-2 py-0.5 rounded-full bg-yellow-500/10 text-yellow-500">
      <AlertCircle className="w-3.5 h-3.5" /> Was Late
    </span>
  );
}

function AssignmentCard({
  assignment,
  moduleName,
  showCountdown,
}: {
  assignment: AssignmentWithCohort;
  moduleName?: string;
  showCountdown: boolean;
}) {
  const dueDate = new Date(assignment.dueDate);

  return (
    <Card hover>
      <CardContent className="p-5 flex flex-col md:flex-row gap-4 justify-between items-start md:items-center">
        <div className="flex gap-4 min-w-0">
          <div className="w-12 h-12 rounded-xl bg-surface-2 border border-border flex items-center justify-center shrink-0">
            <PenLine className="w-5 h-5 text-primary" />
          </div>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="text-base font-semibold text-foreground line-clamp-1">
                {assignment.title}
              </h3>
              <StatusChip assignment={assignment} />
              <LateIndicator assignment={assignment} />
            </div>
            {moduleName && (
              <p className="flex items-center gap-1.5 text-sm text-muted mt-1">
                <BookOpen className="w-3.5 h-3.5" />
                {moduleName}
              </p>
            )}
            <div className="flex flex-wrap gap-x-4 gap-y-2 mt-2">
              <span className="flex items-center gap-1.5 text-xs text-muted">
                <Clock className="w-3.5 h-3.5" />
                Due: {format(dueDate, "PP p")}
              </span>
              {showCountdown && (
                <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-primary">
                  <Hourglass className="w-3.5 h-3.5" />
                  Due in {formatDistanceToNow(dueDate)}
                </span>
              )}
              {assignment.status === "GRADED" && assignment.mySubmission && (
                <span className="flex items-center gap-1.5 text-xs text-green-500 font-medium">
                  <CheckCircle className="w-3.5 h-3.5" />
                  Score: {assignment.mySubmission.obtainedMarks} / {assignment.maxMarks}
                </span>
              )}
            </div>
          </div>
        </div>

        <Link
          to={`/cohort/${assignment.cohortSlug}/curriculum?assignment=${assignment.id}`}
          className="shrink-0 w-full md:w-auto"
        >
          <button className="w-full md:w-auto px-4 py-2 rounded-lg bg-surface-2 hover:bg-surface-3 border border-border text-sm font-medium transition-colors">
            View Assignment
          </button>
        </Link>
      </CardContent>
    </Card>
  );
}

function SummaryCard({
  icon,
  iconBg,
  count,
  label,
}: {
  icon: React.ReactNode;
  iconBg: string;
  count: number;
  label: string;
}) {
  return (
    <Card>
      <CardContent className="p-6">
        <div className="flex items-center gap-4">
          <div className={`p-3 rounded-xl ${iconBg}`}>{icon}</div>
          <div>
            <p className="text-2xl font-bold text-foreground">{count}</p>
            <p className="text-sm text-muted">{label}</p>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

export default function MyAssignments() {
  const { isAuthenticated, isLoading: authLoading } = useAuth();
  const navigate = useNavigate();

  const [assignments, setAssignments] = useState<AssignmentWithCohort[]>([]);
  const [moduleNames, setModuleNames] = useState<Record<number, string>>({});
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Redirect to signin if not authenticated
  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      navigate("/signin?redirect=/my-assignments");
    }
  }, [authLoading, isAuthenticated, navigate]);

  useEffect(() => {
    if (!isAuthenticated) return;

    const fetchAssignments = async () => {
      setIsLoading(true);
      try {
        const res = await api.getMyAssignments();
        const all = [...res.upcoming, ...res.submitted, ...res.overdue, ...res.graded];
        setAssignments(all);

        // Module names aren't in the assignment payload (only a bare module
        // id) — resolve them by reusing the existing curriculum endpoint for
        // each distinct cohort the student has assignments in.
        const cohortSlugs = Array.from(new Set(all.map((a) => a.cohortSlug)));
        const entries = await Promise.all(
          cohortSlugs.map(async (slug) => {
            try {
              const curriculum = await api.getCurriculum(slug);
              return curriculum.modules.map((m) => [m.id, m.title] as const);
            } catch {
              return [] as (readonly [number, string])[];
            }
          }),
        );
        setModuleNames(Object.fromEntries(entries.flat()));
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load assignments");
      } finally {
        setIsLoading(false);
      }
    };

    fetchAssignments();
  }, [isAuthenticated]);

  // Re-bucket the flat list into the 3 requested groups. A graded assignment
  // was necessarily submitted, so it belongs under "Submitted" — the grade
  // itself shows as a per-card detail, not a separate group.
  const { upcoming, submitted, pastDue } = useMemo(() => {
    const upcoming: AssignmentWithCohort[] = [];
    const submitted: AssignmentWithCohort[] = [];
    const pastDue: AssignmentWithCohort[] = [];
    for (const a of assignments) {
      if (a.status === "NOT_SUBMITTED") {
        if (isPast(new Date(a.dueDate))) pastDue.push(a);
        else upcoming.push(a);
      } else {
        submitted.push(a);
      }
    }
    return { upcoming, submitted, pastDue };
  }, [assignments]);

  if (authLoading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="w-8 h-8 rounded-full border-2 border-primary border-t-transparent animate-spin" />
      </div>
    );
  }

  const isEmpty =
    !isLoading && upcoming.length === 0 && submitted.length === 0 && pastDue.length === 0 && !error;

  return (
    <div className="min-h-screen bg-background">
      <StickyHeader alwaysVisible />

      <Section padding="lg" className="pt-16">
        <Container>
          <div className="mb-8">
            <Link
              to="/dashboard"
              className="inline-flex items-center gap-2 text-sm text-muted hover:text-foreground transition-colors mb-4"
            >
              <ArrowLeft className="w-4 h-4" />
              Back to Dashboard
            </Link>
            <h1 className="text-3xl font-bold text-foreground">My Assignments</h1>
            <p className="text-muted mt-2">Track and manage your upcoming and past assignments.</p>
          </div>

          {/* Summary cards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
            {isLoading ? (
              <>
                <SummaryCardSkeleton />
                <SummaryCardSkeleton />
                <SummaryCardSkeleton />
              </>
            ) : (
              <>
                <SummaryCard
                  icon={<Clock className="w-6 h-6 text-primary" />}
                  iconBg="bg-primary/10"
                  count={upcoming.length}
                  label="Upcoming"
                />
                <SummaryCard
                  icon={<CheckCircle className="w-6 h-6 text-blue-500" />}
                  iconBg="bg-blue-500/10"
                  count={submitted.length}
                  label="Submitted"
                />
                <SummaryCard
                  icon={<AlertCircle className="w-6 h-6 text-red-500" />}
                  iconBg="bg-red-500/10"
                  count={pastDue.length}
                  label="Past Due"
                />
              </>
            )}
          </div>

          {isLoading ? (
            <div className="space-y-4">
              <AssignmentCardSkeleton />
              <AssignmentCardSkeleton />
              <AssignmentCardSkeleton />
            </div>
          ) : error ? (
            <div className="p-6 rounded-xl bg-red-500/10 border border-red-500/20 text-red-500 text-center">
              {error}
            </div>
          ) : isEmpty ? (
            <div className="text-center py-24 bg-surface-1 border border-border rounded-xl">
              <FileText className="w-12 h-12 text-muted mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-foreground">No assignments yet</h3>
              <p className="text-sm text-muted mt-1">You don't have any assignments assigned to you.</p>
            </div>
          ) : (
            <div className="space-y-12">
              {upcoming.length > 0 && (
                <section>
                  <h2 className="text-xl font-semibold text-foreground mb-4 flex items-center gap-2">
                    <Clock className="w-5 h-5 text-primary" />
                    Upcoming ({upcoming.length})
                  </h2>
                  <div className="grid grid-cols-1 gap-4">
                    {upcoming.map((a) => (
                      <AssignmentCard
                        key={a.id}
                        assignment={a}
                        moduleName={moduleNames[a.module]}
                        showCountdown
                      />
                    ))}
                  </div>
                </section>
              )}

              {submitted.length > 0 && (
                <section>
                  <h2 className="text-xl font-semibold text-foreground mb-4 flex items-center gap-2">
                    <CheckCircle className="w-5 h-5 text-blue-500" />
                    Submitted ({submitted.length})
                  </h2>
                  <div className="grid grid-cols-1 gap-4">
                    {submitted.map((a) => (
                      <AssignmentCard
                        key={a.id}
                        assignment={a}
                        moduleName={moduleNames[a.module]}
                        showCountdown={false}
                      />
                    ))}
                  </div>
                </section>
              )}

              {pastDue.length > 0 && (
                <section>
                  <h2 className="text-xl font-semibold text-foreground mb-4 flex items-center gap-2">
                    <AlertCircle className="w-5 h-5 text-red-500" />
                    Past Due ({pastDue.length})
                  </h2>
                  <div className="grid grid-cols-1 gap-4">
                    {pastDue.map((a) => (
                      <AssignmentCard
                        key={a.id}
                        assignment={a}
                        moduleName={moduleNames[a.module]}
                        showCountdown={false}
                      />
                    ))}
                  </div>
                </section>
              )}
            </div>
          )}
        </Container>
      </Section>
    </div>
  );
}
