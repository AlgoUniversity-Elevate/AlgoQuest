import React, { useState } from "react";
import { type CurriculumAssignment, api } from "~/lib/api";
import { format, isPast, formatDistanceToNow } from "date-fns";
import { Paperclip, Calendar, CheckCircle, Clock, XCircle, FileText, UploadCloud, AlertCircle, Loader2, Link as LinkIcon, Download } from "lucide-react";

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

  const StatusIcon = () => {
    switch (localAssignment.status) {
      case "GRADED":
        return <CheckCircle className="w-5 h-5 text-green-500" />;
      case "SUBMITTED":
        return <CheckCircle className="w-5 h-5 text-primary" />;
      case "LATE":
        return <AlertCircle className="w-5 h-5 text-yellow-500" />;
      default:
        return <Clock className="w-5 h-5 text-muted" />;
    }
  };

  const StatusLabel = () => {
    switch (localAssignment.status) {
      case "GRADED":
        return "Graded";
      case "SUBMITTED":
        return "Submitted";
      case "LATE":
        return "Submitted Late";
      default:
        return isLate ? "Overdue" : "Pending Submission";
    }
  };

  return (
    <div className="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
      {/* Header */}
      <div className="bg-surface-1 border border-border rounded-xl p-6 md:p-8">
        <div className="flex flex-col md:flex-row md:items-start justify-between gap-6">
          <div className="space-y-3 flex-1">
            <h1 className="text-2xl font-bold text-foreground">{localAssignment.title}</h1>
            <div className="flex flex-wrap gap-4 text-sm">
              <div className="flex items-center gap-1.5 text-muted">
                <Calendar className="w-4 h-4" />
                <span>Due: <strong className="text-foreground">{format(dueDate, "PPP 'at' p")}</strong></span>
              </div>
              <div className="flex items-center gap-1.5 text-muted">
                <StatusIcon />
                <span className="font-medium text-foreground"><StatusLabel /></span>
              </div>
              <div className="flex items-center gap-1.5 text-muted">
                <CheckCircle className="w-4 h-4" />
                <span>Max Marks: <strong className="text-foreground">{localAssignment.maxMarks}</strong></span>
              </div>
            </div>

            {/* Countdown */}
            {!isLate && localAssignment.status === "NOT_SUBMITTED" && (
              <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-primary/10 text-primary text-xs font-semibold uppercase tracking-wider mt-2">
                <Clock className="w-3.5 h-3.5" />
                Due in {formatDistanceToNow(dueDate)}
              </div>
            )}
            {isLate && localAssignment.status === "NOT_SUBMITTED" && (
              <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-red-500/10 text-red-500 text-xs font-semibold uppercase tracking-wider mt-2">
                <AlertCircle className="w-3.5 h-3.5" />
                Overdue by {formatDistanceToNow(dueDate)}
              </div>
            )}
          </div>
        </div>

        {/* Description & Attachment */}
        <div className="mt-8 space-y-6">
          {localAssignment.description && (
            <div className="prose prose-invert max-w-none text-muted-foreground text-sm">
              <div dangerouslySetInnerHTML={{ __html: localAssignment.description }} />
            </div>
          )}

          {localAssignment.attachmentUrl && (
            <div>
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
        </div>
      </div>

      {/* Graded Result */}
      {localAssignment.status === "GRADED" && localAssignment.mySubmission && (
        <div className="bg-green-500/10 border border-green-500/20 rounded-xl p-6 md:p-8 space-y-4">
          <h3 className="text-lg font-semibold text-green-500 flex items-center gap-2">
            <CheckCircle className="w-5 h-5" />
            Graded
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <p className="text-xs font-semibold text-green-500/70 uppercase tracking-wider mb-1">Marks</p>
              <p className="text-3xl font-bold text-foreground">
                {localAssignment.mySubmission.obtainedMarks} <span className="text-base text-muted font-medium">/ {localAssignment.maxMarks}</span>
              </p>
            </div>
            {localAssignment.mySubmission.feedback && (
              <div>
                <p className="text-xs font-semibold text-green-500/70 uppercase tracking-wider mb-1">Feedback</p>
                <p className="text-sm text-foreground bg-black/20 p-3 rounded-lg">
                  {localAssignment.mySubmission.feedback}
                </p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Submission Form / History */}
      <div className="bg-surface-1 border border-border rounded-xl overflow-hidden">
        <div className="px-6 py-4 border-b border-border bg-surface-2">
          <h3 className="text-base font-semibold text-foreground">Your Submission</h3>
        </div>
        
        <div className="p-6 md:p-8 space-y-8">
          {/* Previous Attempts */}
          {localAssignment.mySubmission?.attempts && localAssignment.mySubmission.attempts.length > 0 && (
            <div className="space-y-4">
              <p className="text-sm font-semibold text-muted">Submission History</p>
              <div className="space-y-4">
                {localAssignment.mySubmission.attempts.map((attempt) => (
                  <div key={attempt.id} className="p-4 rounded-lg border border-border bg-surface-2">
                    <div className="flex items-center justify-between mb-3 text-sm">
                      <span className="font-medium text-foreground">Attempt #{attempt.attemptNumber}</span>
                      <span className="text-muted">{format(new Date(attempt.submittedAt), "PP p")}</span>
                    </div>
                    {attempt.textAnswer && (
                      <div className="mb-3">
                        <p className="text-xs text-muted mb-1 uppercase tracking-wider">Answer</p>
                        <p className="text-sm text-foreground bg-surface-1 p-3 rounded border border-border">{attempt.textAnswer}</p>
                      </div>
                    )}
                    {attempt.fileUploadUrl && (
                      <a
                        href={attempt.fileUploadUrl}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-2 text-sm text-primary hover:underline"
                      >
                        <FileText className="w-4 h-4" />
                        View Attached File
                      </a>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* New Submission Form */}
          {canSubmit && (
            <form onSubmit={handleSubmit} className="space-y-5">
              {localAssignment.mySubmission?.attempts && localAssignment.mySubmission.attempts.length > 0 && (
                <div className="pt-4 border-t border-border">
                  <p className="text-sm font-semibold text-foreground mb-4">Submit New Attempt</p>
                </div>
              )}
              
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
                  Text Answer (Optional)
                </label>
                <textarea
                  value={textAnswer}
                  onChange={(e) => setTextAnswer(e.target.value)}
                  placeholder="Type your answer or provide links to your code..."
                  className="w-full h-32 px-4 py-3 bg-background border border-border rounded-lg text-foreground text-sm focus:outline-none focus:ring-2 focus:ring-primary/50 resize-none"
                />
              </div>

              <div className="space-y-2">
                <label className="text-sm font-medium text-foreground block">
                  Attach File (Optional)
                </label>
                <div className="flex items-center gap-4">
                  <label className="cursor-pointer inline-flex items-center gap-2 px-4 py-2 rounded-lg border border-border bg-surface-2 hover:bg-surface-3 transition-colors text-sm font-medium text-foreground">
                    <UploadCloud className="w-4 h-4 text-muted" />
                    <span>Choose File</span>
                    <input
                      type="file"
                      onChange={(e) => setFile(e.target.files?.[0] || null)}
                      className="hidden"
                    />
                  </label>
                  {file && (
                    <span className="text-sm text-muted flex items-center gap-2">
                      <Paperclip className="w-4 h-4" />
                      {file.name}
                    </span>
                  )}
                </div>
              </div>

              <div className="pt-4 flex justify-end">
                <button
                  type="submit"
                  disabled={isSubmitting || (!textAnswer.trim() && !file)}
                  className="inline-flex items-center gap-2 px-6 py-2.5 rounded-lg bg-primary text-white font-medium hover:bg-primary/90 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {isSubmitting ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Submitting...
                    </>
                  ) : (
                    <>
                      <CheckCircle className="w-4 h-4" />
                      Submit Assignment
                    </>
                  )}
                </button>
              </div>
            </form>
          )}

          {!canSubmit && localAssignment.status !== "GRADED" && (
            <div className="p-4 rounded-lg bg-red-500/10 border border-red-500/20 flex gap-3 text-red-500 text-sm">
              <XCircle className="w-5 h-5 shrink-0" />
              <div>
                <p className="font-semibold">Submissions Closed</p>
                <p className="mt-1 opacity-90">
                  The deadline for this assignment has passed and late submissions are not allowed.
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
