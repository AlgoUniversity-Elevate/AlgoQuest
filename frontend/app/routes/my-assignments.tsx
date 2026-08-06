import { useEffect, useState, useMemo } from "react";
import { Link, useNavigate } from "react-router";
import { useAuth } from "~/lib/auth";
import { api, type CurriculumAssignment } from "~/lib/api";
import { Container, Section, Card, CardContent } from "~/components/ui";
import { StickyHeader } from "~/components/vsl";
import { format, isPast } from "date-fns";
import { ArrowLeft, Clock, CheckCircle, AlertCircle, PenLine, FileText } from "lucide-react";

export function meta() {
  return [
    { title: "My Assignments - AlgoUniversity" },
    { name: "description", content: "View all your assignments across cohorts." },
  ];
}

export default function MyAssignments() {
  const { isAuthenticated, isLoading: authLoading } = useAuth();
  const navigate = useNavigate();

  const [upcoming, setUpcoming] = useState<(CurriculumAssignment & { cohortSlug: string })[]>([]);
  const [submitted, setSubmitted] = useState<(CurriculumAssignment & { cohortSlug: string })[]>([]);
  const [late, setLate] = useState<(CurriculumAssignment & { cohortSlug: string })[]>([]);
  const [graded, setGraded] = useState<(CurriculumAssignment & { cohortSlug: string })[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Redirect to signin if not authenticated
  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      navigate("/signin?redirect=/my-assignments");
    }
  }, [authLoading, isAuthenticated, navigate]);

  useEffect(() => {
    const fetchAssignments = async () => {
      if (!isAuthenticated) return;
      try {
        const res = await api.getMyAssignments();
        setUpcoming(res.upcoming);
        setSubmitted(res.submitted);
        setLate(res.overdue);
        setGraded(res.graded);
      } catch (err: any) {
        setError(err.message || "Failed to load assignments");
      } finally {
        setIsLoading(false);
      }
    };

    fetchAssignments();
  }, [isAuthenticated]);

  if (authLoading || (!isAuthenticated && isLoading)) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="w-8 h-8 rounded-full border-2 border-primary border-t-transparent animate-spin" />
      </div>
    );
  }

  const renderAssignmentCard = (assignment: CurriculumAssignment & { cohortSlug: string }) => {
    const dueDate = new Date(assignment.dueDate);
    const isOverdue = isPast(dueDate) && assignment.status === "NOT_SUBMITTED";

    return (
      <Card key={assignment.id} className="hover:border-primary/50 transition-colors">
        <CardContent className="p-5 flex flex-col md:flex-row gap-4 justify-between items-start md:items-center">
          <div className="flex gap-4">
            <div className="w-12 h-12 rounded-xl bg-surface-2 border border-border flex items-center justify-center shrink-0">
              <PenLine className="w-5 h-5 text-primary" />
            </div>
            <div>
              <h3 className="text-base font-semibold text-foreground line-clamp-1">
                {assignment.title}
              </h3>
              <p className="text-sm text-muted mt-1">
                Max Marks: {assignment.maxMarks}
              </p>
              <div className="flex flex-wrap gap-x-4 gap-y-2 mt-2">
                <span className="flex items-center gap-1.5 text-xs text-muted">
                  <Clock className="w-3.5 h-3.5" />
                  Due: {format(dueDate, "PP p")}
                </span>
                {assignment.status === "GRADED" && assignment.mySubmission && (
                  <span className="flex items-center gap-1.5 text-xs text-green-500 font-medium">
                    <CheckCircle className="w-3.5 h-3.5" />
                    Score: {assignment.mySubmission.obtainedMarks} / {assignment.maxMarks}
                  </span>
                )}
                {isOverdue && (
                  <span className="flex items-center gap-1.5 text-xs text-red-500 font-medium">
                    <AlertCircle className="w-3.5 h-3.5" />
                    Overdue
                  </span>
                )}
              </div>
            </div>
          </div>
          
          <Link
            to={`/cohort/${(assignment as any).cohortSlug || "default"}/curriculum?assignment=${assignment.id}`}
            className="shrink-0 w-full md:w-auto"
          >
            <button className="w-full md:w-auto px-4 py-2 rounded-lg bg-surface-2 hover:bg-surface-3 border border-border text-sm font-medium transition-colors">
              View Assignment
            </button>
          </Link>
        </CardContent>
      </Card>
    );
  };

  return (
    <div className="min-h-screen bg-background">
      <StickyHeader alwaysVisible />

      <Section padding="lg" className="pt-16">
        <Container>
          <div className="mb-8">
            <Link to="/dashboard" className="inline-flex items-center gap-2 text-sm text-muted hover:text-foreground transition-colors mb-4">
              <ArrowLeft className="w-4 h-4" />
              Back to Dashboard
            </Link>
            <h1 className="text-3xl font-bold text-foreground">My Assignments</h1>
            <p className="text-muted mt-2">Track and manage your upcoming and past assignments.</p>
          </div>

          {isLoading ? (
            <div className="flex justify-center py-12">
              <div className="w-8 h-8 rounded-full border-2 border-primary border-t-transparent animate-spin" />
            </div>
          ) : error ? (
            <div className="p-6 rounded-xl bg-red-500/10 border border-red-500/20 text-red-500 text-center">
              {error}
            </div>
          ) : upcoming.length === 0 && late.length === 0 && submitted.length === 0 && graded.length === 0 ? (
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
                    {upcoming.map(renderAssignmentCard)}
                  </div>
                </section>
              )}

              {late.length > 0 && (
                <section>
                  <h2 className="text-xl font-semibold text-foreground mb-4 flex items-center gap-2">
                    <AlertCircle className="w-5 h-5 text-red-500" />
                    Overdue & Late ({late.length})
                  </h2>
                  <div className="grid grid-cols-1 gap-4">
                    {late.map(renderAssignmentCard)}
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
                    {submitted.map(renderAssignmentCard)}
                  </div>
                </section>
              )}

              {graded.length > 0 && (
                <section>
                  <h2 className="text-xl font-semibold text-foreground mb-4 flex items-center gap-2">
                    <CheckCircle className="w-5 h-5 text-green-500" />
                    Graded ({graded.length})
                  </h2>
                  <div className="grid grid-cols-1 gap-4">
                    {graded.map(renderAssignmentCard)}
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
