// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useEffect, useId, useState } from "react";
import { X, Loader2 } from "lucide-react";
import { Button, Modal } from "~/components/ui";
import { useAuth } from "~/lib/auth";
import { api, type ShowcaseSubmitData } from "~/lib/api";
import { AnalyticsEvent, track } from "~/lib/analytics";

export function SubmitModal({ onClose, onSuccess }: { onClose: () => void; onSuccess: () => void }) {
  const { user } = useAuth();
  const baseId = useId();
  useEffect(() => {
    track(AnalyticsEvent.SHOWCASE_SUBMIT_OPENED, {});
  }, []);
  const [form, setForm] = useState<ShowcaseSubmitData>({
    name: (user as { name?: string } | null)?.name || "",
    email: "",
    github_id: "",
    project_github_url: "",
    tech_stack: [],
    project_title: "",
    short_description: "",
    demo_video_link: "",
    editCount: 0,
  });
  const [techInput, setTechInput] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  function addTech(e: React.KeyboardEvent<HTMLInputElement>) {
    if (e.key === "Enter" || e.key === ",") {
      e.preventDefault();
      const val = techInput.trim().replace(/,$/, "");
      if (val && !form.tech_stack.includes(val) && form.tech_stack.length < 15) {
        setForm((f) => ({ ...f, tech_stack: [...f.tech_stack, val] }));
      }
      setTechInput("");
    }
  }

  function removeTech(t: string) {
    setForm((f) => ({ ...f, tech_stack: f.tech_stack.filter((x) => x !== t) }));
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    if (!form.tech_stack.length) { setError("Add at least one technology."); return; }
    setSubmitting(true);
    try {
      await api.submitShowcaseProject(form);
      onSuccess();
    } catch (err: unknown) {
      setError((err as { message?: string }).message || "Submission failed.");
    } finally {
      setSubmitting(false);
    }
  }

  const inputCls = "w-full bg-surface-2 border border-border rounded-xl px-4 py-2.5 text-sm text-foreground placeholder:text-muted focus:outline-none focus:ring-2 focus:ring-emerald-500/40 focus:border-emerald-500 transition-colors";

  return (
    <Modal isOpen={true} onClose={onClose} title="Submit Your Project" size="lg">
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label htmlFor={`${baseId}-name`} className="block text-xs font-medium text-muted mb-1.5">Your Name *</label>
          <input id={`${baseId}-name`} className={inputCls} required value={form.name} onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))} placeholder="Arjun Sharma" />
        </div>
        <div>
          <label htmlFor={`${baseId}-email`} className="block text-xs font-medium text-muted mb-1.5">Email <span className="text-muted-foreground">(optional)</span></label>
          <input id={`${baseId}-email`} className={inputCls} type="email" value={form.email} onChange={(e) => setForm((f) => ({ ...f, email: e.target.value }))} placeholder="arjun@example.com" />
        </div>
        <div>
          <label htmlFor={`${baseId}-github`} className="block text-xs font-medium text-muted mb-1.5">GitHub Username *</label>
          <div className="relative">
            <span className="absolute left-4 top-1/2 -translate-y-1/2 text-muted text-sm" aria-hidden="true">@</span>
            <input id={`${baseId}-github`} className={`${inputCls} pl-8`} required value={form.github_id} onChange={(e) => setForm((f) => ({ ...f, github_id: e.target.value }))} placeholder="arjunsharma" />
          </div>
        </div>
        <div>
          <label htmlFor={`${baseId}-repo`} className="block text-xs font-medium text-muted mb-1.5">Project GitHub URL *</label>
          <input id={`${baseId}-repo`} className={inputCls} required type="url" value={form.project_github_url} onChange={(e) => setForm((f) => ({ ...f, project_github_url: e.target.value }))} placeholder="https://github.com/username/project" />
        </div>
        <div>
          <label htmlFor={`${baseId}-title`} className="block text-xs font-medium text-muted mb-1.5">Project Title *</label>
          <input id={`${baseId}-title`} className={inputCls} required value={form.project_title} onChange={(e) => setForm((f) => ({ ...f, project_title: e.target.value }))} placeholder="DevConnect" />
        </div>
        <div>
          <label htmlFor={`${baseId}-tech`} className="block text-xs font-medium text-muted mb-1.5">Tech Stack * <span className="text-muted-foreground font-normal">— Enter or comma to add</span></label>
          <input id={`${baseId}-tech`} className={inputCls} value={techInput} onChange={(e) => setTechInput(e.target.value)} onKeyDown={addTech} placeholder="React, Node.js, PostgreSQL..." />
          {form.tech_stack.length > 0 && (
            <div className="flex flex-wrap gap-1.5 mt-2">
              {form.tech_stack.map((t) => (
                <span key={t} className="flex items-center gap-1 text-xs px-2.5 py-1 rounded-full bg-emerald-500/15 text-emerald-700 dark:text-emerald-400 border border-emerald-500/30">
                  {t}
                  <button
                    type="button"
                    onClick={() => removeTech(t)}
                    aria-label={`Remove ${t}`}
                    className="rounded-full focus:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500"
                  >
                    <X className="w-3 h-3" aria-hidden="true" />
                  </button>
                </span>
              ))}
            </div>
          )}
        </div>
        <div>
          <label htmlFor={`${baseId}-desc`} className="block text-xs font-medium text-muted mb-1.5">Short Description <span className="text-muted-foreground">(optional)</span></label>
          <textarea id={`${baseId}-desc`} className={`${inputCls} resize-none`} rows={3} value={form.short_description} onChange={(e) => setForm((f) => ({ ...f, short_description: e.target.value }))} placeholder="What does it do? What did you learn?" />
        </div>
        <div>
          <label htmlFor={`${baseId}-video`} className="block text-xs font-medium text-muted mb-1.5">Demo / Video Link <span className="text-muted-foreground">(optional)</span></label>
          <input id={`${baseId}-video`} className={inputCls} type="url" value={form.demo_video_link} onChange={(e) => setForm((f) => ({ ...f, demo_video_link: e.target.value }))} placeholder="https://youtu.be/..." />
        </div>

        {error && <p role="alert" className="text-sm text-red-600 dark:text-red-400 bg-red-500/10 border border-red-500/30 rounded-xl px-4 py-3">{error}</p>}

        <div className="flex gap-3 pt-2">
          <Button type="button" variant="ghost" className="flex-1" onClick={onClose}>Cancel</Button>
          <Button type="submit" className="flex-1" disabled={submitting}>
            {submitting && <Loader2 className="w-4 h-4 animate-spin mr-2" aria-hidden="true" />}
            Submit Project
          </Button>
        </div>
      </form>
    </Modal>
  );
}
