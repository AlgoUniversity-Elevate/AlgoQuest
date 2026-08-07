import React, { useState } from "react";
import { motion } from "motion/react";
import { type CurriculumAssignment, type SubmissionAttempt, api } from "~/lib/api";
import { format, isPast, formatDistanceToNow } from "date-fns";
import { Card, CardContent, Badge, Button } from "~/components/ui";
import {
  Paperclip,
  CalendarDays,
  CheckCircle,
  Clock,
  Clock3,
  XCircle,
  FileText,
  UploadCloud,
  AlertCircle,
  Download,
  Award,
  GraduationCap,
  Medal,
  MessageSquare,
  Sparkles,
  History,
  Hourglass,
} from "lucide-react";

// Fades/slides each major section in on mount — the same subtle
// entrance already used for dialogs elsewhere in the app (motion/react).
const fadeInUp = {
  initial: { opacity: 0, y: 14 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.4, ease: "easeOut" as const },
};

const staggerContainer = {
  animate: { transition: { staggerChildren: 0.07 } },
};

const staggerItem = {
  initial: { opacity: 0, y: 10 },
  animate: { opacity: 1, y: 0 },
};

// ── Status chip — same colors/icons/labels as my-assignments.tsx's
// StatusChip, so status reads identically everywhere it appears across the
// feature (mentor dashboard, the assignments list, this view). Sized up
// here so it reads as a prominent hero badge rather than a compact list
// chip. ──
function AssignmentStatusBadge({
  status,
  isLate,
}: {
  status: CurriculumAssignment["status"];
  isLate: boolean;
}) {
  if (status === "GRADED") {
    return (
      <span className="inline-flex items-center gap-2 text-sm font-semibold px-4 py-2 rounded-full bg-green-500/10 text-green-500 ring-1 ring-inset ring-green-500/20">
        <CheckCircle className="w-4 h-4" /> Graded
      </span>
    );
  }
  if (status === "LATE") {
    return (
      <span className="inline-flex items-center gap-2 text-sm font-semibold px-4 py-2 rounded-full bg-yellow-500/10 text-yellow-500 ring-1 ring-inset ring-yellow-500/20">
        <AlertCircle className="w-4 h-4" /> Submitted Late
      </span>
    );
  }
  if (status === "SUBMITTED") {
    return (
      <span className="inline-flex items-center gap-2 text-sm font-semibold px-4 py-2 rounded-full bg-primary/10 text-primary ring-1 ring-inset ring-primary/20">
        <CheckCircle className="w-4 h-4" /> Submitted
      </span>
    );
  }
  if (isLate) {
    return (
      <span className="inline-flex items-center gap-2 text-sm font-semibold px-4 py-2 rounded-full bg-red-500/10 text-red-500 ring-1 ring-inset ring-red-500/20">
        <AlertCircle className="w-4 h-4" /> Overdue
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-2 text-sm font-semibold px-4 py-2 rounded-full bg-surface-2 text-muted ring-1 ring-inset ring-border">
      <Clock className="w-4 h-4" /> Pending Submission
    </span>
  );
}

// Dashboard-style stat tile — same icon-tile + value + label recipe used by
// SummaryCard on the mentor dashboard and My Assignments, so this row reads
// as part of the same design system.
function StatCard({
  icon: Icon,
  iconClassName,
  label,
  value,
}: {
  icon: React.ComponentType<{ className?: string }>;
  iconClassName: string;
  label: string;
  value: string;
}) {
  return (
    <motion.div variants={staggerItem}>
      <Card>
        <CardContent className="p-5 flex items-center gap-4">
          <div className={`w-11 h-11 rounded-xl flex items-center justify-center shrink-0 ${iconClassName}`}>
            <Icon className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <p className="text-lg font-bold text-foreground truncate">{value}</p>
            <p className="text-xs text-muted">{label}</p>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}

type JourneyState = "complete" | "current" | "upcoming";
interface JourneyStep {
  key: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  state: JourneyState;
  caption?: string;
}

// A small horizontal stepper — Published → Submitted → Graded — giving the
// student an at-a-glance sense of where their work sits in the pipeline.
function SubmissionJourney({ steps }: { steps: JourneyStep[] }) {
  return (
    <Card>
      <CardContent className="p-6 md:p-8">
        <p className="text-xs font-semibold text-muted uppercase tracking-wide mb-6">Submission Journey</p>
        <div className="flex items-center">
          {steps.map((step, i) => (
            <React.Fragment key={step.key}>
              <div className="w-14 sm:w-20 flex justify-center shrink-0">
                <div
                  className={`w-11 h-11 rounded-full border-2 flex items-center justify-center shrink-0 transition-colors ${
                    step.state === "complete"
                      ? "bg-green-500/10 border-green-500 text-green-500"
                      : step.state === "current"
                        ? "bg-primary/10 border-primary text-primary"
                        : "bg-surface-2 border-border text-muted"
                  }`}
                >
                  <step.icon className="w-5 h-5" />
                </div>
              </div>
              {i < steps.length - 1 && (
                <div
                  className={`flex-1 h-0.5 mx-1 rounded-full transition-colors ${
                    step.state === "complete" ? "bg-green-500/40" : "bg-border"
                  }`}
                />
              )}
            </React.Fragment>
          ))}
        </div>
        <div className="flex mt-3">
          {steps.map((step, i) => (
            <React.Fragment key={step.key}>
              <div className="w-14 sm:w-20 shrink-0 text-center px-1">
                <p
                  className={`text-xs sm:text-sm font-semibold ${
                    step.state === "upcoming" ? "text-muted" : "text-foreground"
                  }`}
                >
                  {step.label}
                </p>
                {step.caption && <p className="text-[11px] text-muted mt-0.5 leading-snug">{step.caption}</p>}
              </div>
              {i < steps.length - 1 && <div className="flex-1 mx-1" />}
            </React.Fragment>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}

// One card per submission attempt, styled like a commit card — a numbered
// marker, an "Attempt #N" headline, a relative timestamp, and the answer
// body — connected by a continuous rail so the history reads as a timeline.
function SubmissionAttemptCard({ attempt, isLatest }: { attempt: SubmissionAttempt; isLatest: boolean }) {
  return (
    <motion.div variants={staggerItem} className="relative flex gap-4">
      <div
        className={`relative z-10 w-10 h-10 rounded-full border-2 flex items-center justify-center shrink-0 font-bold text-sm bg-card ${
          isLatest ? "border-primary text-primary" : "border-border text-muted"
        }`}
      >
        {attempt.attemptNumber}
      </div>
      <Card hover className={`flex-1 min-w-0 ${isLatest ? "border-primary/40" : ""}`}>
        <CardContent className="p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
            <div className="flex items-center gap-2">
              <span className="text-sm font-semibold text-foreground">Attempt #{attempt.attemptNumber}</span>
              {isLatest && (
                <Badge variant="primary" size="sm">
                  Latest
                </Badge>
              )}
            </div>
            <span className="text-xs text-muted">{format(new Date(attempt.submittedAt), "PP p")}</span>
          </div>

          {attempt.textAnswer && (
            <div className="mb-3">
              <p className="text-xs text-muted uppercase tracking-wide mb-1.5 font-medium">Answer</p>
              <p className="text-sm text-foreground bg-surface-2 p-3.5 rounded-lg border border-border/60 leading-relaxed whitespace-pre-wrap">
                {attempt.textAnswer}
              </p>
            </div>
          )}

          {attempt.fileUploadUrl ? (
            <a
              href={attempt.fileUploadUrl}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-2 text-sm font-medium text-primary hover:underline"
            >
              <FileText className="w-4 h-4" />
              View Attached File
            </a>
          ) : (
            <span className="inline-flex items-center gap-2 text-xs text-muted">
              <Paperclip className="w-3.5 h-3.5" />
              No attachment
            </span>
          )}
        </CardContent>
      </Card>
    </motion.div>
  );
}

export function AssignmentContent({
  assignment,
  cohortSlug,
}: {
  assignment: CurriculumAssignment;
  cohortSlug: string;
}) {
  const [textAnswer, setTextAnswer] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  // Create a local copy to update immediately on submit
  const [localAssignment, setLocalAssignment] = useState<CurriculumAssignment>(assignment);

  const dueDate = new Date(localAssignment.dueDate);
  const isLate = isPast(dueDate);
  const canSubmit = localAssignment.status !== "GRADED" && (!isLate || localAssignment.allowLateSubmission);
  const attempts = localAssignment.mySubmission?.attempts ?? [];
  const hasAttempts = attempts.length > 0;
  const isGraded = localAssignment.status === "GRADED" && !!localAssignment.mySubmission;
  const isPendingReview = hasAttempts && !isGraded;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!textAnswer.trim() && !file) {
      setError("Please provide a text answer or attach a file.");
      return;
    }

    setIsSubmitting(true);
    setError("");
    setSuccessMsg("");

    const formData = new FormData();
    formData.append("textAnswer", textAnswer);
    if (file) {
      formData.append("fileUpload", file);
    }

    try {
      const res = await api.submitAssignment(cohortSlug, localAssignment.id, formData);
      setLocalAssignment((prev) => ({
        ...prev,
        status: isLate ? "LATE" : "SUBMITTED",
        mySubmission: res.submission,
      }));
      setSuccessMsg("Assignment submitted successfully!");
      setTextAnswer("");
      setFile(null);
    } catch (err: any) {
      setError(err.message || "Failed to submit assignment. Please try again.");
    } finally {
      setIsSubmitting(false);
    }
  };

  const dueCaption =
    localAssignment.status === "NOT_SUBMITTED"
      ? isLate
        ? `Overdue by ${formatDistanceToNow(dueDate)}`
        : `Due in ${formatDistanceToNow(dueDate)}`
      : undefined;

  const latestAttempt = localAssignment.mySubmission?.latestAttempt;
  const scorePercent = isGraded
    ? Math.min(100, Math.max(0, (Number(localAssignment.mySubmission!.obtainedMarks) / Number(localAssignment.maxMarks)) * 100))
    : 0;

  const journeySteps: JourneyStep[] = [
    {
      key: "published",
      label: "Published",
      icon: Sparkles,
      state: "complete",
      caption: localAssignment.publishedAt ? format(new Date(localAssignment.publishedAt), "PP") : undefined,
    },
    {
      key: "submitted",
      label: "Submitted",
      icon: UploadCloud,
      state: hasAttempts ? "complete" : canSubmit ? "current" : "upcoming",
      caption: latestAttempt
        ? formatDistanceToNow(new Date(latestAttempt.submittedAt), { addSuffix: true })
        : canSubmit
          ? "Awaiting submission"
          : "Not submitted",
    },
    {
      key: "graded",
      label: "Graded",
      icon: Medal,
      state: isGraded ? "complete" : hasAttempts ? "current" : "upcoming",
      caption: isGraded && localAssignment.mySubmission?.gradedAt
        ? formatDistanceToNow(new Date(localAssignment.mySubmission.gradedAt), { addSuffix: true })
        : hasAttempts
          ? "Pending review"
          : "Not yet",
    },
  ];

  return (
    <div className="space-y-8 md:space-y-10">
      {/* Hero */}
      <motion.div {...fadeInUp}>
        <Card className="relative overflow-hidden">
          <div
            className="absolute -top-28 -right-28 w-80 h-80 bg-primary/10 rounded-full blur-3xl pointer-events-none"
            aria-hidden="true"
          />
          <div
            className="absolute -bottom-28 -left-16 w-72 h-72 bg-primary/5 rounded-full blur-3xl pointer-events-none"
            aria-hidden="true"
          />
          <CardContent className="relative p-6 md:p-12">
            <Badge variant="primary" size="sm" className="inline-flex items-center gap-1.5">
              <GraduationCap className="w-3.5 h-3.5" />
              Practice Sheet Assignment
            </Badge>

            <h1 className="text-3xl md:text-4xl font-bold text-foreground leading-tight tracking-tight mt-4">
              {localAssignment.title}
            </h1>

            {localAssignment.description && (
              <div
                className="prose prose-invert max-w-2xl text-sm md:text-base text-muted leading-relaxed mt-3"
                dangerouslySetInnerHTML={{ __html: localAssignment.description }}
              />
            )}

            {/* Status + score + due caption */}
            <div className="flex flex-wrap items-center gap-3 mt-7">
              <AssignmentStatusBadge status={localAssignment.status} isLate={isLate} />
              {isGraded && (
                <span className="inline-flex items-center gap-1.5 text-sm font-semibold text-foreground">
                  <Award className="w-4 h-4 text-green-500" />
                  {localAssignment.mySubmission!.obtainedMarks} / {localAssignment.maxMarks}
                </span>
              )}
              {dueCaption && (
                <span
                  className={`inline-flex items-center gap-1.5 text-xs font-medium ${isLate ? "text-red-500" : "text-muted"}`}
                >
                  <Clock3 className="w-3.5 h-3.5" />
                  {dueCaption}
                </span>
              )}
            </div>

            {localAssignment.attachmentUrl && (
              <div className="mt-7 pt-7 border-t border-border/60">
                <p className="text-xs font-semibold text-muted uppercase tracking-wider mb-3">Attachment</p>
                <a
                  href={localAssignment.attachmentUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-3 p-3 rounded-lg border border-border bg-surface-2 hover:bg-surface-3 transition-colors text-sm font-medium text-foreground"
                >
                  <div className="w-8 h-8 rounded bg-primary/10 flex items-center justify-center text-primary shrink-0">
                    <Download className="w-4 h-4" />
                  </div>
                  View Attachment
                </a>
              </div>
            )}
          </CardContent>
        </Card>
      </motion.div>

      {/* Quick stats */}
      <motion.div
        variants={staggerContainer}
        initial="initial"
        animate="animate"
        className="grid grid-cols-2 lg:grid-cols-4 gap-4"
      >
        <StatCard
          icon={UploadCloud}
          iconClassName="bg-blue-500/10 text-blue-500"
          label="Submitted"
          value={latestAttempt ? format(new Date(latestAttempt.submittedAt), "MMM d") : "—"}
        />
        <StatCard
          icon={CalendarDays}
          iconClassName="bg-primary/10 text-primary"
          label="Due Date"
          value={format(dueDate, "MMM d")}
        />
        <StatCard
          icon={Award}
          iconClassName="bg-yellow-500/10 text-yellow-500"
          label="Max Marks"
          value={String(localAssignment.maxMarks)}
        />
        <StatCard
          icon={History}
          iconClassName="bg-purple-500/10 text-purple-400"
          label="Attempts"
          value={String(attempts.length)}
        />
      </motion.div>

      {/* Evaluation Result — the centerpiece once graded */}
      {isGraded && (
        <motion.div {...fadeInUp}>
          <Card className="relative overflow-hidden border-green-500/30 bg-gradient-to-b from-green-500/[0.06] to-transparent">
            <CardContent className="p-6 md:p-12 text-center">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-green-500/10 text-green-500 text-xs font-semibold uppercase tracking-wider mb-6">
                <Sparkles className="w-3.5 h-3.5" />
                Evaluation Result
              </div>

              <p className="text-6xl md:text-7xl font-bold text-green-500 tabular-nums tracking-tight">
                {localAssignment.mySubmission!.obtainedMarks}
                <span className="text-2xl md:text-3xl text-muted font-medium"> / {localAssignment.maxMarks}</span>
              </p>

              <div className="max-w-xs mx-auto mt-6">
                <div className="w-full h-2 rounded-full bg-surface-2 overflow-hidden">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${scorePercent}%` }}
                    transition={{ duration: 0.8, ease: "easeOut", delay: 0.2 }}
                    className="h-full rounded-full bg-green-500"
                  />
                </div>
              </div>

              {localAssignment.mySubmission!.gradedAt && (
                <p className="flex items-center justify-center gap-1.5 text-xs text-muted mt-4">
                  <Clock className="w-3.5 h-3.5" />
                  Graded {formatDistanceToNow(new Date(localAssignment.mySubmission!.gradedAt!), { addSuffix: true })}
                </p>
              )}

              {localAssignment.mySubmission!.feedback && (
                <div className="mt-9 pt-9 border-t border-border/60 text-left max-w-xl mx-auto">
                  <p className="flex items-center gap-1.5 text-xs font-semibold text-muted uppercase tracking-wide mb-2">
                    <MessageSquare className="w-3.5 h-3.5" />
                    Instructor Feedback
                  </p>
                  <p className="text-sm text-foreground bg-surface-1 border border-border rounded-xl p-4 leading-relaxed whitespace-pre-wrap">
                    {localAssignment.mySubmission!.feedback}
                  </p>
                </div>
              )}
            </CardContent>
          </Card>
        </motion.div>
      )}

      {/* Pending review — fills the same slot as Evaluation Result before grading */}
      {isPendingReview && (
        <motion.div {...fadeInUp}>
          <Card>
            <CardContent className="p-8 md:p-10 text-center">
              <div className="w-14 h-14 rounded-full bg-primary/10 flex items-center justify-center mx-auto mb-4">
                <Hourglass className="w-6 h-6 text-primary" />
              </div>
              <h3 className="text-base font-semibold text-foreground">Pending Instructor Review</h3>
              <p className="text-sm text-muted mt-1 max-w-sm mx-auto">
                Your submission has been received and is waiting to be graded. Your score and feedback will appear
                here once it's ready.
              </p>
            </CardContent>
          </Card>
        </motion.div>
      )}

      {/* Submission journey */}
      <motion.div {...fadeInUp}>
        <SubmissionJourney steps={journeySteps} />
      </motion.div>

      {/* Submission history */}
      {hasAttempts ? (
        <div>
          <h2 className="flex items-center gap-2 text-base font-semibold text-foreground mb-5">
            <History className="w-4 h-4 text-muted" />
            Submission History
          </h2>
          <motion.div variants={staggerContainer} initial="initial" animate="animate" className="space-y-5">
            {attempts.map((attempt) => (
              <SubmissionAttemptCard
                key={attempt.id}
                attempt={attempt}
                isLatest={attempt.id === latestAttempt?.id}
              />
            ))}
          </motion.div>
        </div>
      ) : (
        <motion.div {...fadeInUp} className="text-center py-14 bg-surface-1 border border-dashed border-border rounded-2xl">
          <div className="w-14 h-14 rounded-full bg-surface-2 flex items-center justify-center mx-auto mb-4">
            <UploadCloud className="w-6 h-6 text-muted" />
          </div>
          <h3 className="text-base font-semibold text-foreground">No submission yet</h3>
          <p className="text-sm text-muted mt-1 max-w-sm mx-auto">
            {canSubmit
              ? "Complete the form below to submit your work for this assignment."
              : "The deadline has passed and no submission was made."}
          </p>
        </motion.div>
      )}

      {/* New submission form */}
      {canSubmit && (
        <motion.div {...fadeInUp}>
          <Card>
            <CardContent className="p-6 md:p-10">
              <h3 className="text-lg font-semibold text-foreground mb-6">
                {hasAttempts ? "Submit New Attempt" : "Your Submission"}
              </h3>

              <form onSubmit={handleSubmit} className="space-y-6">
                {error && (
                  <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-500 text-sm">
                    {error}
                  </div>
                )}
                {successMsg && (
                  <div className="p-3 rounded-lg bg-green-500/10 border border-green-500/20 text-green-500 text-sm">
                    {successMsg}
                  </div>
                )}

                <div className="space-y-2">
                  <label className="text-sm font-medium text-foreground block">
                    Text Answer <span className="text-muted font-normal">(Optional)</span>
                  </label>
                  <textarea
                    value={textAnswer}
                    onChange={(e) => setTextAnswer(e.target.value)}
                    placeholder="Type your answer or provide links to your code..."
                    className="w-full h-36 px-4 py-3.5 bg-background border border-border rounded-xl text-foreground text-sm leading-relaxed focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary/50 resize-none transition-colors"
                  />
                </div>

                <div className="space-y-2">
                  <label className="text-sm font-medium text-foreground block">
                    Attach File <span className="text-muted font-normal">(Optional)</span>
                  </label>
                  <label className="group flex flex-col items-center justify-center gap-2 px-6 py-8 rounded-xl border-2 border-dashed border-border hover:border-primary/50 focus-within:border-primary/50 focus-within:ring-2 focus-within:ring-primary/30 bg-surface-2/50 hover:bg-surface-2 transition-colors text-center cursor-pointer">
                    <div className="w-10 h-10 rounded-full bg-surface-3 group-hover:bg-primary/10 flex items-center justify-center transition-colors">
                      <UploadCloud className="w-5 h-5 text-muted group-hover:text-primary transition-colors" />
                    </div>
                    {file ? (
                      <span className="text-sm font-medium text-foreground flex items-center gap-2">
                        <Paperclip className="w-4 h-4" />
                        {file.name}
                      </span>
                    ) : (
                      <span className="text-sm font-medium text-foreground">Click to upload a file</span>
                    )}
                    <input
                      type="file"
                      onChange={(e) => setFile(e.target.files?.[0] || null)}
                      className="sr-only"
                    />
                  </label>
                </div>

                <div className="pt-2 flex justify-end">
                  <Button type="submit" size="lg" loading={isSubmitting} disabled={!textAnswer.trim() && !file}>
                    <CheckCircle className="w-4 h-4" />
                    Submit Assignment
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>
        </motion.div>
      )}

      {!canSubmit && localAssignment.status !== "GRADED" && (
        <motion.div
          {...fadeInUp}
          className="p-4 rounded-lg bg-red-500/10 border border-red-500/20 flex gap-3 text-red-500 text-sm"
        >
          <XCircle className="w-5 h-5 shrink-0" />
          <div>
            <p className="font-semibold">Submissions Closed</p>
            <p className="mt-1 opacity-90">
              The deadline for this assignment has passed and late submissions are not allowed.
            </p>
          </div>
        </motion.div>
      )}
    </div>
  );
}
