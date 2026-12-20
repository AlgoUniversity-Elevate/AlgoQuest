// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";
import { Check, Copy, Loader2 } from "lucide-react";
import { useAuth } from "~/lib/auth";
import { publicProfileApi, type PublicProfileSettings } from "~/lib/api";

const HANDLE_PATTERN = /^[a-z0-9][a-z0-9_-]{2,29}$/;

type SectionKey = "show_badges" | "show_streak" | "show_projects" | "show_certificates";

const SECTIONS: { key: SectionKey; label: string; hint: string }[] = [
  { key: "show_badges", label: "Badges", hint: "Streak badges you have unlocked" },
  { key: "show_streak", label: "Learning streak", hint: "Current and longest streak, active days" },
  { key: "show_projects", label: "Projects", hint: "Your approved showcase projects" },
  { key: "show_certificates", label: "Certificates", hint: "Certificates you have earned" },
];

export default function PublicProfileSettingsPage() {
  const { isAuthenticated, isLoading: authLoading } = useAuth();
  const navigate = useNavigate();

  const [server, setServer] = useState<PublicProfileSettings | null>(null);
  const [form, setForm] = useState<PublicProfileSettings | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!authLoading && !isAuthenticated) navigate("/signin");
  }, [authLoading, isAuthenticated, navigate]);

  useEffect(() => {
    if (authLoading || !isAuthenticated) return;
    let cancelled = false;
    publicProfileApi
      .getMine()
      .then((data) => {
        if (cancelled) return;
        setServer(data);
        setForm(data);
      })
      .catch(() => {
        if (!cancelled) setError("Could not load your profile settings.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [authLoading, isAuthenticated]);

  const handleValid = form ? HANDLE_PATTERN.test(form.handle.trim().toLowerCase()) : false;

  async function save() {
    if (!form || !handleValid) return;
    setSaving(true);
    setError(null);
    setSaved(false);
    try {
      const updated = await publicProfileApi.updateMine({
        ...form,
        handle: form.handle.trim().toLowerCase(),
      });
      setServer(updated);
      setForm(updated);
      setSaved(true);
    } catch (err) {
      setError(
        err instanceof Error && err.message
          ? err.message
          : "Could not save. The handle may already be taken.",
      );
    } finally {
      setSaving(false);
    }
  }

  const profileUrl =
    typeof window !== "undefined" && server ? `${window.location.origin}/u/${server.handle}` : "";

  async function copyLink() {
    try {
      await navigator.clipboard.writeText(profileUrl);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setError("Could not copy the link. Select and copy it manually.");
    }
  }

  if (authLoading || loading) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-gray-950 text-white">
        <Loader2 className="h-6 w-6 animate-spin" />
      </main>
    );
  }

  if (!form || !server) {
    return (
      <main className="mx-auto min-h-screen max-w-xl bg-gray-950 px-4 py-10 text-white">
        <p className="text-red-400">{error ?? "Could not load your profile settings."}</p>
      </main>
    );
  }

  return (
    <main className="mx-auto min-h-screen max-w-xl space-y-6 bg-gray-950 px-4 py-10 text-white">
      <div>
        <h1 className="text-2xl font-bold">Public portfolio</h1>
        <p className="mt-1 text-sm text-gray-400">
          Share your achievements with recruiters through a public link. Your profile is private until
          you turn this on.
        </p>
      </div>

      <label className="flex items-start gap-3 rounded-xl border border-white/10 bg-gray-900 p-4">
        <input
          type="checkbox"
          className="mt-1 h-4 w-4"
          checked={form.is_public}
          onChange={(e) => setForm({ ...form, is_public: e.target.checked })}
        />
        <span>
          <span className="block font-medium">Make my portfolio public</span>
          <span className="block text-sm text-gray-400">
            Anyone with the link can see the sections you choose below.
          </span>
        </span>
      </label>

      <div className="space-y-3 rounded-xl border border-white/10 bg-gray-900 p-4">
        <div>
          <label htmlFor="handle" className="block text-sm font-medium">
            Profile handle
          </label>
          <div className="mt-1 flex items-center gap-1 text-gray-400">
            <span className="text-sm">/u/</span>
            <input
              id="handle"
              value={form.handle}
              maxLength={30}
              onChange={(e) => setForm({ ...form, handle: e.target.value.toLowerCase() })}
              className="w-full rounded-md border border-white/10 bg-gray-800 px-3 py-2 text-white"
            />
          </div>
          {!handleValid && (
            <p className="mt-1 text-xs text-red-400">
              3-30 characters: lowercase letters, numbers, - or _.
            </p>
          )}
        </div>
        <div>
          <label htmlFor="headline" className="block text-sm font-medium">
            Headline (optional)
          </label>
          <input
            id="headline"
            value={form.headline}
            maxLength={140}
            onChange={(e) => setForm({ ...form, headline: e.target.value })}
            placeholder="Aspiring backend engineer"
            className="mt-1 w-full rounded-md border border-white/10 bg-gray-800 px-3 py-2 text-white"
          />
        </div>
      </div>

      <fieldset className="space-y-3 rounded-xl border border-white/10 bg-gray-900 p-4">
        <legend className="px-1 text-sm font-medium">What people can see</legend>
        {SECTIONS.map((s) => (
          <label key={s.key} className="flex items-start gap-3">
            <input
              type="checkbox"
              className="mt-1 h-4 w-4"
              checked={form[s.key]}
              onChange={(e) => setForm({ ...form, [s.key]: e.target.checked })}
            />
            <span>
              <span className="block text-sm font-medium">{s.label}</span>
              <span className="block text-xs text-gray-400">{s.hint}</span>
            </span>
          </label>
        ))}
      </fieldset>

      {error && <p className="text-sm text-red-400">{error}</p>}

      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={save}
          disabled={saving || !handleValid}
          className="rounded-md bg-emerald-600 px-4 py-2 font-medium text-white hover:bg-emerald-500 disabled:opacity-50"
        >
          {saving ? "Saving..." : "Save changes"}
        </button>
        {saved && <span className="text-sm text-emerald-400">Saved</span>}
      </div>

      {server.is_public ? (
        <div className="space-y-2 rounded-xl border border-emerald-500/30 bg-gray-900 p-4">
          <p className="text-sm font-medium">Your public link</p>
          <div className="flex items-center gap-2">
            <input
              readOnly
              value={profileUrl}
              className="w-full rounded-md border border-white/10 bg-gray-800 px-3 py-2 text-sm text-gray-200"
            />
            <button
              type="button"
              onClick={copyLink}
              className="flex shrink-0 items-center gap-1 rounded-md border border-white/10 px-3 py-2 text-sm hover:bg-white/5"
            >
              {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
              {copied ? "Copied" : "Copy link"}
            </button>
          </div>
          <Link to={`/u/${server.handle}`} className="text-sm text-emerald-400 hover:underline">
            View my public page
          </Link>
        </div>
      ) : (
        <p className="text-sm text-gray-400">Your portfolio is currently private.</p>
      )}
    </main>
  );
}
