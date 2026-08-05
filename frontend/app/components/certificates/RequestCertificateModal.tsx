"use client";

import { useState } from "react";
import { motion } from "framer-motion";
import { X, Loader2 } from "lucide-react";
import { Button } from "~/components/ui";
import { api, type CertificateRequestSubmitData } from "~/lib/api";

export function RequestCertificateModal({
  cohortSlug,
  cohortName,
  onClose,
  onSuccess,
}: {
  cohortSlug: string;
  cohortName: string;
  onClose: () => void;
  onSuccess: () => void;
}) {
  const [form, setForm] = useState<CertificateRequestSubmitData>({
    project_url: "",
    demo_url: "",
    linkedin_url: "",
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await api.submitCertificateRequest(cohortSlug, form);
      onSuccess();
    } catch (err: unknown) {
      setError((err as { message?: string }).message || "Submission failed.");
    } finally {
      setSubmitting(false);
    }
  }

  const inputCls =
    "w-full bg-surface-2 border border-border rounded-xl px-4 py-2.5 text-sm text-foreground placeholder:text-muted focus:outline-none focus:border-emerald-500 transition-colors";

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/70 backdrop-blur-sm" onClick={onClose} />
      <motion.div
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        exit={{ opacity: 0, scale: 0.95 }}
        className="relative w-full max-w-lg bg-surface-1 border border-border rounded-2xl shadow-2xl max-h-[90vh] overflow-y-auto"
      >
        <div className="sticky top-0 bg-surface-1 border-b border-border px-6 py-4 flex items-center justify-between rounded-t-2xl z-10">
          <h2 className="text-lg font-semibold text-foreground">Request Your Certificate</h2>
          <button onClick={onClose} className="text-muted hover:text-foreground transition-colors">
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          <p className="text-sm text-muted">
            You've completed every module of <span className="text-foreground font-medium">{cohortName}</span>.
            Share proof of your work — a mentor and then an RM will review before your certificate is issued.
          </p>
          <div>
            <label className="block text-xs font-medium text-muted mb-1.5">Project / Proof of Work URL *</label>
            <input
              className={inputCls}
              required
              type="url"
              value={form.project_url}
              onChange={(e) => setForm((f) => ({ ...f, project_url: e.target.value }))}
              placeholder="https://github.com/username/project"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-muted mb-1.5">
              Demo / Video Link <span className="text-muted-foreground">(optional)</span>
            </label>
            <input
              className={inputCls}
              type="url"
              value={form.demo_url}
              onChange={(e) => setForm((f) => ({ ...f, demo_url: e.target.value }))}
              placeholder="https://youtu.be/..."
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-muted mb-1.5">
              LinkedIn Profile <span className="text-muted-foreground">(optional)</span>
            </label>
            <input
              className={inputCls}
              type="url"
              value={form.linkedin_url}
              onChange={(e) => setForm((f) => ({ ...f, linkedin_url: e.target.value }))}
              placeholder="https://linkedin.com/in/username"
            />
          </div>

          {error && (
            <p className="text-sm text-red-400 bg-red-900/20 border border-red-800/40 rounded-xl px-4 py-3">
              {error}
            </p>
          )}

          <div className="flex gap-3 pt-2">
            <Button type="button" variant="ghost" className="flex-1" onClick={onClose}>
              Cancel
            </Button>
            <Button type="submit" className="flex-1" disabled={submitting}>
              {submitting && <Loader2 className="w-4 h-4 animate-spin mr-2" />}
              Submit Request
            </Button>
          </div>
        </form>
      </motion.div>
    </div>
  );
}
