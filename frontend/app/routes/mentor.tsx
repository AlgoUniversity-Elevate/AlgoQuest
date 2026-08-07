import { useEffect, useState, type ReactNode } from "react";
import { Link, useNavigate } from "react-router";
import { useAuth } from "~/lib/auth";
import { useToast } from "~/lib/toast";
import { api, type Cohort, type CurriculumModule, type CurriculumAssignment, type AssignmentSubmission } from "~/lib/api";
import { Container, Section, Card, CardContent, Button } from "~/components/ui";
import { StickyHeader } from "~/components/vsl";
import {
  ArrowLeft,
  Plus,
  Edit2,
  Trash2,
  CheckCircle,
  Clock,
  AlertCircle,
  FileText,
  Download,
  Users,
  Loader2,
  BookOpen,
  Hourglass,
  Award,
  Percent,
  RefreshCw,
  X,
  Paperclip,
} from "lucide-react";
import { format, isPast, formatDistanceToNow } from "date-fns";
import { motion, AnimatePresence } from "motion/react";

export function meta() {
  return [
    { title: "Mentor Dashboard - AlgoUniversity" },
  ];
}

type ModuleSummary = {
  active: number;
  pendingReviews: number;
  avgScore: number | null;
  submissionRate: number;
};

// ── Skeletons — same recipe used on the student My Assignments page
// (rounded bg-zinc-800 animate-pulse), adapted to this dashboard's own
// card shapes. ──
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
            <SkeletonBox className="h-8 w-14 mb-1" />
            <SkeletonBox className="h-4 w-24" />
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

function AssignmentCardSkeleton() {
  return (
    <Card>
      <CardContent className="p-5">
        <div className="flex items-start justify-between gap-4 mb-4">
          <div className="flex-1 min-w-0">
            <SkeletonBox className="h-6 w-2/3 mb-2" />
            <SkeletonBox className="h-4 w-1/3" />
          </div>
          <SkeletonBox className="h-6 w-16 rounded-full" />
        </div>
        <SkeletonBox className="h-2 w-full rounded-full mb-3" />
        <div className="flex gap-4">
          <SkeletonBox className="h-4 w-20" />
          <SkeletonBox className="h-4 w-24" />
          <SkeletonBox className="h-4 w-20" />
        </div>
      </CardContent>
    </Card>
  );
}

function SubmissionRowSkeleton() {
  return (
    <Card>
      <CardContent className="p-4 flex items-center justify-between">
        <div className="flex-1 min-w-0">
          <SkeletonBox className="h-4 w-40 mb-2" />
          <SkeletonBox className="h-3 w-24" />
        </div>
        <SkeletonBox className="h-9 w-24 rounded-lg" />
      </CardContent>
    </Card>
  );
}

// ── Empty state — same shape used elsewhere in the app: icon, bold title,
// muted subtitle, all centered inside a bordered card. ──
function EmptyState({ icon, title, description }: { icon: ReactNode; title: string; description: string }) {
  return (
    <div className="text-center py-16 bg-surface-1 border border-dashed border-border rounded-2xl">
      <div className="w-14 h-14 rounded-full bg-surface-2 flex items-center justify-center mx-auto mb-4">
        {icon}
      </div>
      <h3 className="text-lg font-semibold text-foreground">{title}</h3>
      <p className="text-sm text-muted mt-1 max-w-sm mx-auto">{description}</p>
    </div>
  );
}

function SummaryCard({
  icon,
  iconBg,
  value,
  label,
}: {
  icon: ReactNode;
  iconBg: string;
  value: string;
  label: string;
}) {
  return (
    <Card>
      <CardContent className="p-6">
        <div className="flex items-center gap-4">
          <div className={`p-3 rounded-xl ${iconBg}`}>{icon}</div>
          <div className="min-w-0">
            <p className="text-2xl font-bold text-foreground">{value}</p>
            <p className="text-sm text-muted">{label}</p>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

// ── Submission status chip — Pending Review / Late / Graded, the three
// states a submission row can actually be in (a row only exists once a
// student has submitted, so NOT_SUBMITTED never appears here). ──
function SubmissionStatusChip({ submission }: { submission: AssignmentSubmission }) {
  if (submission.status === "GRADED") {
    return (
      <span className="inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded-full bg-purple-500/10 text-purple-400">
        <CheckCircle className="w-3.5 h-3.5" /> Graded
      </span>
    );
  }
  if (submission.status === "LATE") {
    return (
      <span className="inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded-full bg-red-500/10 text-red-500">
        <AlertCircle className="w-3.5 h-3.5" /> Late
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded-full bg-yellow-500/10 text-yellow-500">
      <Clock className="w-3.5 h-3.5" /> Pending Review
    </span>
  );
}

function getInitials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "?";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}

const AVATAR_COLORS = [
  "bg-primary/15 text-primary",
  "bg-blue-500/15 text-blue-400",
  "bg-purple-500/15 text-purple-400",
  "bg-green-500/15 text-green-500",
  "bg-yellow-500/15 text-yellow-500",
];

function avatarColorFor(seed: string): string {
  let hash = 0;
  for (let i = 0; i < seed.length; i++) hash = (hash * 31 + seed.charCodeAt(i)) | 0;
  return AVATAR_COLORS[Math.abs(hash) % AVATAR_COLORS.length];
}

function SubmissionCard({
  submission,
  maxMarks,
  onReview,
}: {
  submission: AssignmentSubmission;
  maxMarks: number;
  onReview: () => void;
}) {
  const submittedAt = submission.latestAttempt?.submittedAt;
  const hasAttachment = !!submission.latestAttempt?.fileUploadUrl;

  return (
    <Card hover>
      <CardContent className="p-4 sm:p-5 flex items-center gap-4">
        <div
          className={`w-11 h-11 rounded-full flex items-center justify-center font-bold text-sm shrink-0 ${avatarColorFor(submission.studentName)}`}
        >
          {getInitials(submission.studentName)}
        </div>

        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2 flex-wrap">
            <p className="font-semibold text-foreground truncate">{submission.studentName}</p>
            {submission.gradedAt && (
              <span className="text-sm font-semibold text-purple-400 shrink-0">
                {submission.obtainedMarks} / {maxMarks}
              </span>
            )}
          </div>
          <p className="text-xs text-muted truncate">{submission.studentEmail}</p>
          <div className="flex items-center gap-3 mt-2 flex-wrap">
            <SubmissionStatusChip submission={submission} />
            {submittedAt && (
              <span className="flex items-center gap-1 text-xs text-muted">
                <Clock className="w-3.5 h-3.5" />
                {formatDistanceToNow(new Date(submittedAt), { addSuffix: true })}
              </span>
            )}
            {hasAttachment && (
              <a
                href={submission.latestAttempt!.fileUploadUrl!}
                target="_blank"
                rel="noreferrer"
                onClick={(e) => e.stopPropagation()}
                className="flex items-center gap-1 text-xs text-primary hover:underline"
              >
                <Paperclip className="w-3.5 h-3.5" /> Open Attachment
              </a>
            )}
          </div>
        </div>

        <Button size="sm" variant={submission.gradedAt ? "secondary" : "primary"} onClick={onReview} className="shrink-0">
          {submission.gradedAt ? "Edit Grade" : "Review Submission"}
        </Button>
      </CardContent>
    </Card>
  );
}

function GradingDialog({
  submission,
  maxMarks,
  gradeData,
  onChangeGradeData,
  isGrading,
  onCancel,
  onSubmit,
}: {
  submission: AssignmentSubmission;
  maxMarks: number;
  gradeData: { obtainedMarks: number; feedback: string };
  onChangeGradeData: (data: { obtainedMarks: number; feedback: string }) => void;
  isGrading: boolean;
  onCancel: () => void;
  onSubmit: (e: React.FormEvent) => void;
}) {
  const submittedAt = submission.latestAttempt?.submittedAt;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        className="absolute inset-0 bg-black/60 backdrop-blur-sm"
        onClick={() => !isGrading && onCancel()}
      />
      <motion.div
        initial={{ opacity: 0, scale: 0.95, y: 8 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        exit={{ opacity: 0, scale: 0.95, y: 8 }}
        transition={{ duration: 0.15 }}
        className="relative w-full max-w-2xl max-h-[88vh] flex flex-col bg-surface-1 border border-border rounded-2xl shadow-2xl overflow-hidden"
      >
        {/* Header */}
        <div className="shrink-0 flex items-center justify-between gap-4 px-6 py-4 border-b border-border">
          <div className="flex items-center gap-3 min-w-0">
            <div
              className={`w-10 h-10 rounded-full flex items-center justify-center font-bold text-sm shrink-0 ${avatarColorFor(submission.studentName)}`}
            >
              {getInitials(submission.studentName)}
            </div>
            <div className="min-w-0">
              <h3 className="text-base font-semibold text-foreground truncate">{submission.studentName}</h3>
              <p className="text-xs text-muted truncate">{submission.studentEmail}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={onCancel}
            disabled={isGrading}
            className="shrink-0 p-1.5 rounded-lg text-muted hover:text-foreground hover:bg-surface-2 transition-colors disabled:opacity-50"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={onSubmit} className="flex-1 min-h-0 flex flex-col">
          {/* Scrollable content */}
          <div className="flex-1 overflow-y-auto px-6 py-5 space-y-6">
            <div>
              <div className="flex items-center justify-between mb-2">
                <p className="text-xs font-semibold text-muted uppercase tracking-wide">Submission</p>
                <SubmissionStatusChip submission={submission} />
              </div>
              {submittedAt && (
                <p className="flex items-center gap-1.5 text-xs text-muted mb-3">
                  <Clock className="w-3.5 h-3.5" />
                  Submitted {formatDistanceToNow(new Date(submittedAt), { addSuffix: true })}
                </p>
              )}
              <div className="p-4 bg-surface-2 rounded-xl text-sm whitespace-pre-wrap text-foreground">
                {submission.latestAttempt?.textAnswer || "No text provided"}
              </div>
              {submission.latestAttempt?.fileUploadUrl && (
                <a
                  href={submission.latestAttempt.fileUploadUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-3 inline-flex items-center gap-2 text-sm text-primary hover:underline"
                >
                  <Download className="w-4 h-4" /> Open Attachment
                </a>
              )}
            </div>

            <div className="border-t border-border/60 pt-5">
              <label className="block text-sm font-medium text-foreground mb-2">Score</label>
              <div className="flex items-center gap-2">
                <input
                  type="number"
                  step="0.1"
                  required
                  autoFocus
                  value={gradeData.obtainedMarks}
                  onChange={(e) => onChangeGradeData({ ...gradeData, obtainedMarks: parseFloat(e.target.value) })}
                  className="w-24 text-center text-2xl font-bold rounded-xl bg-surface-2 border border-border px-3 py-2.5 text-foreground focus:outline-none focus:ring-2 focus:ring-primary/50"
                />
                <span className="text-2xl font-bold text-muted">/ {maxMarks}</span>
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-foreground mb-2">Feedback</label>
              <textarea
                required
                value={gradeData.feedback}
                onChange={(e) => onChangeGradeData({ ...gradeData, feedback: e.target.value })}
                placeholder="Share feedback with the student..."
                className="w-full rounded-xl bg-surface-2 border border-border px-4 py-3 text-foreground min-h-[160px] resize-y focus:outline-none focus:ring-2 focus:ring-primary/50"
              />
            </div>
          </div>

          {/* Sticky footer */}
          <div className="shrink-0 flex items-center justify-end gap-3 px-6 py-4 border-t border-border bg-surface-1">
            <Button type="button" variant="secondary" disabled={isGrading} onClick={onCancel}>
              Cancel
            </Button>
            <Button type="submit" loading={isGrading}>
              {isGrading ? "Saving..." : "Save Grade"}
            </Button>
          </div>
        </form>
      </motion.div>
    </div>
  );
}

function AssignmentCard({
  assignment,
  moduleName,
  onViewSubmissions,
  onEdit,
  onDelete,
}: {
  assignment: CurriculumAssignment;
  moduleName?: string;
  onViewSubmissions: () => void;
  onEdit: () => void;
  onDelete: () => void;
}) {
  const isDraft = !assignment.publishedAt || new Date(assignment.publishedAt) > new Date();
  const dueDate = new Date(assignment.dueDate);
  const isUpcoming = !isPast(dueDate);

  const stats = assignment.statistics;
  const totalEnrolled = stats?.total_enrolled ?? 0;
  const totalSubmitted = stats?.total_submitted ?? 0;
  const gradedCount = stats?.graded_count ?? 0;
  const pendingReview = Math.max(0, totalSubmitted - gradedCount);
  const submissionPercent = totalEnrolled > 0 ? Math.min(100, Math.round((totalSubmitted / totalEnrolled) * 100)) : 0;

  return (
    <Card hover>
      <CardContent className="p-5">
        <div className="flex items-start justify-between gap-4 mb-3">
          <div className="min-w-0">
            <h3 className="text-lg font-bold text-foreground line-clamp-1">{assignment.title}</h3>
            {moduleName && (
              <p className="flex items-center gap-1.5 text-sm text-muted mt-1">
                <BookOpen className="w-3.5 h-3.5" />
                {moduleName}
              </p>
            )}
          </div>
          <span
            className={`shrink-0 px-2.5 py-1 text-xs font-medium rounded-full ${
              isDraft ? "bg-yellow-500/15 text-yellow-500" : "bg-green-500/15 text-green-500"
            }`}
          >
            {isDraft ? "Draft" : "Published"}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs text-muted mb-4">
          <span className="flex items-center gap-1.5">
            <Clock className="w-3.5 h-3.5" />
            Due {format(dueDate, "PP p")}
          </span>
          <span className={`flex items-center gap-1.5 font-medium ${isUpcoming ? "text-primary" : "text-red-500"}`}>
            <Hourglass className="w-3.5 h-3.5" />
            {isUpcoming ? `Due in ${formatDistanceToNow(dueDate)}` : `Overdue by ${formatDistanceToNow(dueDate)}`}
          </span>
        </div>

        {/* Submission progress */}
        <div className="mb-4">
          <div className="flex items-center justify-between mb-1.5 text-xs">
            <span className="text-muted">
              {totalSubmitted} / {totalEnrolled} submitted
            </span>
            <span className="font-semibold text-foreground">{submissionPercent}%</span>
          </div>
          <div className="w-full bg-surface-2 rounded-full h-2">
            <div
              className="h-full bg-primary rounded-full transition-all duration-500"
              style={{ width: `${submissionPercent}%` }}
            />
          </div>
        </div>

        {/* Stats row */}
        <div className="flex flex-wrap items-center gap-2 mb-4">
          <span className="inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded-full bg-green-500/10 text-green-500">
            <CheckCircle className="w-3.5 h-3.5" /> {totalSubmitted} Submitted
          </span>
          {pendingReview > 0 && (
            <span className="inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded-full bg-yellow-500/10 text-yellow-500">
              <Clock className="w-3.5 h-3.5" /> {pendingReview} Pending Review
            </span>
          )}
          {gradedCount > 0 && stats?.avg_marks !== undefined && (
            <span className="inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded-full bg-purple-500/10 text-purple-400">
              <Award className="w-3.5 h-3.5" /> Avg {Number(stats.avg_marks).toFixed(1)} / {assignment.maxMarks}
            </span>
          )}
        </div>

        <div className="flex items-center gap-2 pt-3 border-t border-border/60">
          <button
            onClick={onViewSubmissions}
            className="flex-1 px-3 py-2 bg-surface-2 hover:bg-surface-3 border border-border rounded-lg text-sm font-medium transition-colors"
          >
            View Submissions
          </button>
          <button
            onClick={onEdit}
            title="Edit assignment"
            className="p-2 bg-surface-2 hover:bg-surface-3 border border-border rounded-lg text-muted transition-colors"
          >
            <Edit2 className="w-4 h-4" />
          </button>
          <button
            onClick={onDelete}
            title="Delete assignment"
            className="p-2 bg-surface-2 hover:bg-red-500/10 hover:text-red-500 border border-border rounded-lg text-muted transition-colors"
          >
            <Trash2 className="w-4 h-4" />
          </button>
        </div>
      </CardContent>
    </Card>
  );
}

export default function MentorDashboard() {
  const { user, isAuthenticated, isLoading: authLoading } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();

  const [cohorts, setCohorts] = useState<Cohort[]>([]);
  const [selectedCohortSlug, setSelectedCohortSlug] = useState<string>("");
  const [modules, setModules] = useState<CurriculumModule[]>([]);
  const [selectedModuleId, setSelectedModuleId] = useState<number | null>(null);

  const [assignments, setAssignments] = useState<CurriculumAssignment[]>([]);
  const [isLoadingAssignments, setIsLoadingAssignments] = useState(false);
  const [summary, setSummary] = useState<ModuleSummary | null>(null);
  const [isLoadingSummary, setIsLoadingSummary] = useState(false);

  // Create / Edit mode
  const [isFormOpen, setIsFormOpen] = useState(false);
  const [editingAssignment, setEditingAssignment] = useState<CurriculumAssignment | null>(null);
  const [formData, setFormData] = useState({
    title: "",
    description: "",
    due_date: "",
    allow_late_submission: false,
    max_marks: 10,
    published_at: "",
  });
  const [fileToUpload, setFileToUpload] = useState<File | null>(null);

  // Delete confirmation
  const [confirmDeleteAssignment, setConfirmDeleteAssignment] = useState<CurriculumAssignment | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);

  // Submissions view
  const [viewingAssignment, setViewingAssignment] = useState<CurriculumAssignment | null>(null);
  const [submissions, setSubmissions] = useState<AssignmentSubmission[]>([]);
  const [isLoadingSubmissions, setIsLoadingSubmissions] = useState(false);
  const [gradingSubmission, setGradingSubmission] = useState<AssignmentSubmission | null>(null);
  const [gradeData, setGradeData] = useState({ obtainedMarks: 0, feedback: "" });
  const [isGrading, setIsGrading] = useState(false);

  useEffect(() => {
    if (!authLoading && (!isAuthenticated || !user?.isStaff)) {
      navigate("/");
    }
  }, [authLoading, isAuthenticated, user, navigate]);

  useEffect(() => {
    if (user?.isStaff) {
      api.getCohorts().then(res => setCohorts(res.cohorts)).catch(console.error);
    }
  }, [user]);

  useEffect(() => {
    if (selectedCohortSlug) {
      api.getCohortCurriculum(selectedCohortSlug).then(res => {
        setModules(res.modules);
        setSelectedModuleId(null);
        setAssignments([]);
        setSummary(null);
      }).catch(console.error);
    }
  }, [selectedCohortSlug]);

  useEffect(() => {
    if (selectedCohortSlug && selectedModuleId) {
      loadAssignments();
    }
  }, [selectedCohortSlug, selectedModuleId]);

  // Aggregates the four summary-card numbers from the already-fetched
  // assignment list, plus a real average score resolved via the existing
  // per-assignment detail endpoint (its statistics include avgMarks, which
  // the module-level list endpoint doesn't compute).
  const loadSummary = async (list: CurriculumAssignment[], cohortSlug: string) => {
    if (list.length === 0) {
      setSummary({ active: 0, pendingReviews: 0, avgScore: null, submissionRate: 0 });
      return;
    }
    setIsLoadingSummary(true);
    try {
      const now = new Date();
      const active = list.filter((a) => a.publishedAt && new Date(a.publishedAt) <= now).length;

      const totalSubmitted = list.reduce((sum, a) => sum + (a.statistics?.total_submitted ?? 0), 0);
      const totalGraded = list.reduce((sum, a) => sum + (a.statistics?.graded_count ?? 0), 0);
      const totalEnrolled = list.reduce((sum, a) => sum + (a.statistics?.total_enrolled ?? 0), 0);
      const pendingReviews = Math.max(0, totalSubmitted - totalGraded);
      const submissionRate = totalEnrolled > 0 ? (totalSubmitted / totalEnrolled) * 100 : 0;

      const details = await Promise.all(
        list.map((a) => api.getMentorAssignmentDetail(cohortSlug, a.id).catch(() => null)),
      );
      let weightedSum = 0;
      let weightCount = 0;
      for (const d of details) {
        const stats = d?.assignment.statistics;
        if (stats && stats.graded_count > 0) {
          weightedSum += Number(stats.avg_marks) * stats.graded_count;
          weightCount += stats.graded_count;
        }
      }
      const avgScore = weightCount > 0 ? weightedSum / weightCount : null;

      // The list endpoint's per-assignment statistics don't include
      // avgMarks (only the detail endpoint computes it) — merge the
      // detail-fetched statistics back onto each card so "Average score"
      // can render per-assignment, not just in the summary row above.
      setAssignments((prev) =>
        prev.map((a) => {
          const detail = details.find((d) => d?.assignment.id === a.id);
          return detail ? { ...a, statistics: detail.assignment.statistics } : a;
        }),
      );

      setSummary({ active, pendingReviews, avgScore, submissionRate });
    } finally {
      setIsLoadingSummary(false);
    }
  };

  const loadAssignments = async () => {
    if (!selectedCohortSlug || !selectedModuleId) return;
    setIsLoadingAssignments(true);
    try {
      const res = await api.getMentorModuleAssignments(selectedCohortSlug, selectedModuleId);
      setAssignments(res.assignments);
      loadSummary(res.assignments, selectedCohortSlug);
    } catch (e) {
      console.error(e);
    } finally {
      setIsLoadingAssignments(false);
    }
  };

  const loadSubmissions = async (assignment: CurriculumAssignment) => {
    if (!selectedCohortSlug) return;
    // Set the viewing assignment immediately so the submissions screen (and
    // its loading indicator) shows right away, instead of only after the
    // fetch resolves.
    setViewingAssignment(assignment);
    setSubmissions([]);
    setIsLoadingSubmissions(true);
    try {
      const res = await api.getMentorAssignmentSubmissions(selectedCohortSlug, assignment.id);
      setSubmissions(res.submissions);
    } catch (e) {
      console.error(e);
    } finally {
      setIsLoadingSubmissions(false);
    }
  };

  const handleDeleteAssignment = async () => {
    if (!selectedCohortSlug || !confirmDeleteAssignment) return;
    setIsDeleting(true);
    try {
      await api.deleteMentorAssignment(selectedCohortSlug, confirmDeleteAssignment.id);
      toast.success("Assignment deleted successfully.");
      setConfirmDeleteAssignment(null);
      await loadAssignments();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to delete assignment.");
    } finally {
      setIsDeleting(false);
    }
  };

  const handleSaveAssignment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedCohortSlug || !selectedModuleId) return;

    const form = new FormData();
    form.append("title", formData.title);
    form.append("description", formData.description);
    form.append("dueDate", new Date(formData.due_date).toISOString());
    // Capitalized "True"/"False" — Django's BooleanField.to_python() only
    // recognizes that casing for string values; lowercase "true"/"false"
    // (what String(bool) produces) raises a ValidationError server-side.
    form.append("allowLateSubmission", formData.allow_late_submission ? "True" : "False");
    form.append("maxMarks", String(formData.max_marks));
    if (formData.published_at) {
      form.append("publishedAt", new Date(formData.published_at).toISOString());
    }
    // else: omit the field entirely for a draft. Sending an empty string
    // reaches Django's DateTimeField.to_python('') directly (raw model
    // .create()/.save(), no DRF coercion) and raises a ValidationError —
    // omitting the key leaves it unset, which the view defaults to None.

    if (fileToUpload) {
      form.append("attachment", fileToUpload);
    }

    try {
      if (editingAssignment) {
        await api.updateMentorAssignment(selectedCohortSlug, editingAssignment.id, form);
        toast.success("Assignment updated successfully.");
      } else {
        await api.createMentorAssignment(selectedCohortSlug, selectedModuleId, form);
        toast.success("Assignment created successfully.");
      }
      setIsFormOpen(false);
      setEditingAssignment(null);
      setFileToUpload(null);
      loadAssignments();
    } catch (err) {
      console.error(err);
      toast.error(err instanceof Error ? err.message : "Failed to save assignment.");
    }
  };

  const handleGradeSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedCohortSlug || !gradingSubmission || !viewingAssignment) return;

    setIsGrading(true);
    try {
      await api.gradeMentorSubmission(selectedCohortSlug, gradingSubmission.id, gradeData);
      toast.success("Grade saved successfully.");
      setGradingSubmission(null);
      await loadSubmissions(viewingAssignment); // refresh submissions
      loadAssignments(); // refresh summary stats + card counts too
    } catch (err) {
      console.error(err);
      toast.error(err instanceof Error ? err.message : "Failed to submit grade.");
    } finally {
      setIsGrading(false);
    }
  };

  const openEditForm = (a: CurriculumAssignment) => {
    setEditingAssignment(a);
    const tzoffset = (new Date()).getTimezoneOffset() * 60000;
    const toDatetimeLocal = (isoStr: string) => {
      if (!isoStr) return "";
      return new Date(new Date(isoStr).getTime() - tzoffset).toISOString().slice(0, 16);
    };

    setFormData({
      title: a.title,
      description: a.description,
      due_date: toDatetimeLocal(a.dueDate),
      allow_late_submission: a.allowLateSubmission,
      max_marks: a.maxMarks,
      published_at: a.publishedAt ? toDatetimeLocal(a.publishedAt) : "",
    });
    setIsFormOpen(true);
  };

  if (authLoading || !user?.isStaff) return null;

  const selectedModuleName = modules.find((m) => m.id === selectedModuleId)?.title;

  return (
    <div className="min-h-screen bg-background">
      <StickyHeader alwaysVisible />
      <Section padding="lg" className="pt-16">
        <Container>
          <div className="mb-8 flex items-center justify-between">
            <div>
              <Link to="/dashboard" className="inline-flex items-center gap-2 text-sm text-muted hover:text-foreground transition-colors mb-4">
                <ArrowLeft className="w-4 h-4" />
                Back to Dashboard
              </Link>
              <h1 className="text-3xl font-bold text-foreground flex items-center gap-3">
                <Users className="w-8 h-8 text-primary" />
                Mentor Dashboard
              </h1>
              <p className="text-muted mt-2">Create, manage, and grade assignments across your cohorts.</p>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
            {/* Sidebar Controls */}
            <div className="lg:col-span-1 space-y-6">
              <div>
                <label className="block text-sm font-medium text-foreground mb-2">Select Cohort</label>
                <select
                  value={selectedCohortSlug}
                  onChange={(e) => setSelectedCohortSlug(e.target.value)}
                  className="w-full rounded-lg bg-surface-2 border border-border px-4 py-2.5 text-foreground focus:outline-none focus:ring-2 focus:ring-primary/50"
                >
                  <option value="">-- Choose a Cohort --</option>
                  {cohorts.map(c => (
                    <option key={c.slug} value={c.slug}>{c.name}</option>
                  ))}
                </select>
              </div>

              {selectedCohortSlug && modules.length > 0 && (
                <div>
                  <label className="block text-sm font-medium text-foreground mb-2">Select Module</label>
                  <select
                    value={selectedModuleId || ""}
                    onChange={(e) => {
                      setSelectedModuleId(Number(e.target.value));
                      setViewingAssignment(null);
                      setIsFormOpen(false);
                    }}
                    className="w-full rounded-lg bg-surface-2 border border-border px-4 py-2.5 text-foreground focus:outline-none focus:ring-2 focus:ring-primary/50"
                  >
                    <option value="">-- Choose a Module --</option>
                    {modules.map(m => (
                      <option key={m.id} value={m.id}>{m.title}</option>
                    ))}
                  </select>
                </div>
              )}
            </div>

            {/* Main Content Area */}
            <div className="lg:col-span-3">
              {!selectedModuleId ? (
                <EmptyState
                  icon={<BookOpen className="w-6 h-6 text-muted" />}
                  title="Select a module to manage assignments"
                  description="Choose a cohort and module from the left to view, create, and grade assignments."
                />
              ) : viewingAssignment ? (
                // Submissions View
                <div>
                  <div className="flex items-center justify-between mb-6">
                    <button onClick={() => setViewingAssignment(null)} className="flex items-center gap-2 text-sm text-muted hover:text-foreground">
                      <ArrowLeft className="w-4 h-4" />
                      Back to Assignments
                    </button>
                    <h2 className="text-xl font-bold">{viewingAssignment.title} - Submissions</h2>
                  </div>

                  {isLoadingSubmissions ? (
                    <div className="space-y-4">
                      <SubmissionRowSkeleton />
                      <SubmissionRowSkeleton />
                      <SubmissionRowSkeleton />
                    </div>
                  ) : submissions.length === 0 ? (
                    <EmptyState
                      icon={<Users className="w-6 h-6 text-muted" />}
                      title="No submissions yet"
                      description="Once students submit their work for this assignment, it will show up here for grading."
                    />
                  ) : (
                    <div className="space-y-4">
                      {submissions.map(sub => (
                        <SubmissionCard
                          key={sub.id}
                          submission={sub}
                          maxMarks={viewingAssignment.maxMarks}
                          onReview={() => {
                            setGradingSubmission(sub);
                            setGradeData({
                              obtainedMarks: sub.obtainedMarks || 0,
                              feedback: sub.feedback || "",
                            });
                          }}
                        />
                      ))}
                    </div>
                  )}
                </div>
              ) : isFormOpen ? (
                // Form View
                <Card>
                  <CardContent className="p-6">
                    <h2 className="text-xl font-bold mb-6">{editingAssignment ? "Edit Assignment" : "New Assignment"}</h2>
                    <form onSubmit={handleSaveAssignment} className="space-y-4">
                      <div>
                        <label className="block text-sm mb-1">Title</label>
                        <input type="text" required value={formData.title} onChange={e => setFormData({...formData, title: e.target.value})} className="w-full rounded-lg bg-surface-1 border border-border px-3 py-2 text-foreground" />
                      </div>
                      <div>
                        <label className="block text-sm mb-1">Instructions / Description</label>
                        <textarea required value={formData.description} onChange={e => setFormData({...formData, description: e.target.value})} className="w-full rounded-lg bg-surface-1 border border-border px-3 py-2 text-foreground min-h-[100px]" />
                      </div>
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <label className="block text-sm mb-1">Due Date</label>
                          <input type="datetime-local" required value={formData.due_date} onChange={e => setFormData({...formData, due_date: e.target.value})} className="w-full rounded-lg bg-surface-1 border border-border px-3 py-2 text-foreground" />
                        </div>
                        <div>
                          <label className="block text-sm mb-1">Published At (Leave empty for Draft)</label>
                          <input type="datetime-local" value={formData.published_at} onChange={e => setFormData({...formData, published_at: e.target.value})} className="w-full rounded-lg bg-surface-1 border border-border px-3 py-2 text-foreground" />
                        </div>
                      </div>
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <label className="block text-sm mb-1">Max Marks</label>
                          <input type="number" required value={formData.max_marks} onChange={e => setFormData({...formData, max_marks: parseFloat(e.target.value)})} className="w-full rounded-lg bg-surface-1 border border-border px-3 py-2 text-foreground" />
                        </div>
                        <div className="flex items-center mt-6">
                          <input type="checkbox" id="allowLate" checked={formData.allow_late_submission} onChange={e => setFormData({...formData, allow_late_submission: e.target.checked})} className="mr-2" />
                          <label htmlFor="allowLate" className="text-sm">Allow Late Submissions</label>
                        </div>
                      </div>
                      <div>
                        <label className="block text-sm mb-1">Attachment</label>
                        <input type="file" onChange={e => setFileToUpload(e.target.files?.[0] || null)} className="w-full text-sm" />
                      </div>
                      <div className="pt-4 flex gap-3">
                        <button type="button" onClick={() => setIsFormOpen(false)} className="px-4 py-2 rounded-lg border border-border hover:bg-surface-2 text-sm">Cancel</button>
                        <button type="submit" className="px-4 py-2 rounded-lg bg-primary text-primary-foreground text-sm font-medium">Save</button>
                      </div>
                    </form>
                  </CardContent>
                </Card>
              ) : (
                // Assignments List
                <div>
                  <div className="flex items-center justify-between mb-6">
                    <h2 className="text-xl font-bold text-foreground">Assignments</h2>
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => loadAssignments()}
                        disabled={isLoadingAssignments}
                        title="Refresh"
                        className="p-2.5 bg-surface-2 hover:bg-surface-3 border border-border rounded-lg text-muted transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                      >
                        <RefreshCw className={`w-4 h-4 ${isLoadingAssignments ? "animate-spin" : ""}`} />
                      </button>
                      <Button
                        size="sm"
                        onClick={() => {
                          setEditingAssignment(null);
                          setFormData({ title: "", description: "", due_date: "", allow_late_submission: false, max_marks: 10, published_at: "" });
                          setFileToUpload(null);
                          setIsFormOpen(true);
                        }}
                      >
                        <Plus className="w-4 h-4" /> Create Assignment
                      </Button>
                    </div>
                  </div>

                  {/* Summary cards */}
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
                    {isLoadingAssignments || isLoadingSummary || !summary ? (
                      <>
                        <SummaryCardSkeleton />
                        <SummaryCardSkeleton />
                        <SummaryCardSkeleton />
                        <SummaryCardSkeleton />
                      </>
                    ) : (
                      <>
                        <SummaryCard
                          icon={<CheckCircle className="w-6 h-6 text-primary" />}
                          iconBg="bg-primary/10"
                          value={String(summary.active)}
                          label="Active Assignments"
                        />
                        <SummaryCard
                          icon={<Clock className="w-6 h-6 text-yellow-500" />}
                          iconBg="bg-yellow-500/10"
                          value={String(summary.pendingReviews)}
                          label="Pending Reviews"
                        />
                        <SummaryCard
                          icon={<Award className="w-6 h-6 text-purple-400" />}
                          iconBg="bg-purple-500/10"
                          value={summary.avgScore !== null ? summary.avgScore.toFixed(1) : "—"}
                          label="Average Score"
                        />
                        <SummaryCard
                          icon={<Percent className="w-6 h-6 text-blue-500" />}
                          iconBg="bg-blue-500/10"
                          value={`${Math.round(summary.submissionRate)}%`}
                          label="Submission Rate"
                        />
                      </>
                    )}
                  </div>

                  {isLoadingAssignments ? (
                    <div className="space-y-4">
                      <AssignmentCardSkeleton />
                      <AssignmentCardSkeleton />
                    </div>
                  ) : assignments.length === 0 ? (
                    <EmptyState
                      icon={<FileText className="w-6 h-6 text-muted" />}
                      title="No assignments yet"
                      description="Create your first assignment for this module to start collecting submissions."
                    />
                  ) : (
                    <div className="space-y-4">
                      {assignments.map(a => (
                        <AssignmentCard
                          key={a.id}
                          assignment={a}
                          moduleName={selectedModuleName}
                          onViewSubmissions={() => loadSubmissions(a)}
                          onEdit={() => openEditForm(a)}
                          onDelete={() => setConfirmDeleteAssignment(a)}
                        />
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        </Container>
      </Section>

      {/* Delete Confirmation Modal */}
      {confirmDeleteAssignment && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm">
          <div className="bg-surface-1 border border-border rounded-xl p-6 max-w-sm w-full mx-4 shadow-xl">
            <h3 className="text-base font-semibold text-foreground mb-2">
              Delete "{confirmDeleteAssignment.title}"?
            </h3>
            <p className="text-sm text-muted mb-6">
              This action cannot be undone. All student submissions for this assignment will also be deleted.
            </p>
            <div className="flex gap-3 justify-end">
              <button
                onClick={() => setConfirmDeleteAssignment(null)}
                disabled={isDeleting}
                className="text-sm text-muted hover:text-foreground px-4 py-2 rounded-lg border border-border transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Cancel
              </button>
              <button
                onClick={handleDeleteAssignment}
                disabled={isDeleting}
                className="inline-flex items-center gap-2 text-sm font-medium bg-red-600 hover:bg-red-700 text-white px-4 py-2 rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {isDeleting && <Loader2 className="w-4 h-4 animate-spin" />}
                {isDeleting ? "Deleting..." : "Delete"}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Grading Dialog */}
      <AnimatePresence>
        {gradingSubmission && viewingAssignment && (
          <GradingDialog
            submission={gradingSubmission}
            maxMarks={viewingAssignment.maxMarks}
            gradeData={gradeData}
            onChangeGradeData={setGradeData}
            isGrading={isGrading}
            onCancel={() => setGradingSubmission(null)}
            onSubmit={handleGradeSubmit}
          />
        )}
      </AnimatePresence>
    </div>
  );
}
