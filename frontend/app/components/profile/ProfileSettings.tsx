// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useState, type FormEvent } from "react";
import {
  Check, Loader2, Camera, Mail, MapPin, Globe,
  LinkedinIcon, GithubIcon, User,
} from "lucide-react";
import { Button, Card, CardContent, Input } from "~/components/ui";
import { useAuth } from "~/lib/auth";
import { useToast } from "~/lib/toast";
import { api, type ProfileData } from "~/lib/api";
import { AnalyticsEvent, track } from "~/lib/analytics";
import { getInitials } from "~/routes/profile";

export function Settings({
  profile,
  onSaved,
  onCancel,
}: {
  profile: ProfileData;
  onSaved: (updated: ProfileData["user"]) => void;
  onCancel: () => void;
}) {
  const toast = useToast();
  const [form, setForm] = useState({
    name: profile.user.name,
    phone: profile.user.phone,
    location: profile.user.location,
    bio: profile.user.bio,
    linkedinUrl: profile.user.linkedinUrl,
    githubUrl: profile.user.githubUrl,
    websiteUrl: profile.user.websiteUrl,
  });
  const [isSaving, setIsSaving] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setIsSaving(true);
    try {
      const result = await api.updateProfile(form);
      track(AnalyticsEvent.PROFILE_UPDATED, { fields: Object.keys(form) });
      onSaved(result.user);
      toast.success("Profile saved!");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to save");
    } finally {
      setIsSaving(false);
    }
  };

  const initials = getInitials(profile.user.name);

  return (
    <div className="max-w-3xl mx-auto">
      <div className="rounded-2xl border border-border bg-surface-1 overflow-hidden">
        <div className="p-6 border-b border-border">
          <h2 className="text-xl font-bold text-foreground">
            Profile Settings
          </h2>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-6">
          {/* Avatar section */}
          <div className="flex items-center gap-5 pb-6 border-b border-border">
            {profile.user.avatar ? (
              <img
                src={profile.user.avatar}
                alt={profile.user.name}
                className="w-16 h-16 rounded-full object-cover ring-4 ring-surface-3"
              />
            ) : (
              <div className="w-16 h-16 rounded-full bg-gradient-to-br from-primary to-purple-600 flex items-center justify-center ring-4 ring-surface-3">
                <span className="text-xl font-bold text-white">{initials}</span>
              </div>
            )}
            <div>
              <p className="text-sm font-semibold text-foreground mb-0.5">
                Profile Picture
              </p>
              <p className="text-xs text-muted">
                Your avatar is shown across the platform.
              </p>
            </div>
          </div>

          {/* Form fields 2-col grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Full Name */}
            <div>
              <label
                htmlFor="name-input"
                className="block text-sm font-medium text-foreground mb-1.5"
              >
                Full Name
              </label>
              <input
                id="name-input"
                type="text"
                value={form.name}
                onChange={(e) =>
                  setForm((f) => ({ ...f, name: e.target.value }))
                }
                placeholder="Your name"
                required
                className="w-full px-3 py-2.5 rounded-lg bg-surface-2 border border-border text-foreground text-sm focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary placeholder:text-muted transition-colors"
              />
            </div>

            {/* Email — disabled */}
            <div>
              <label
                htmlFor="email-input"
                className="block text-sm font-medium text-foreground mb-1.5"
              >
                Email Address
              </label>
              <input
                id="email-input"
                type="text"
                value={profile.user.email}
                disabled
                className="w-full px-3 py-2.5 rounded-lg bg-surface-2 border border-border text-muted text-sm cursor-not-allowed opacity-60"
              />
              <p className="mt-1 text-xs text-muted">Email cannot be changed</p>
            </div>

            {/* Phone */}
            <div>
              <label
                htmlFor="phone-input"
                className="block text-sm font-medium text-foreground mb-1.5"
              >
                Phone Number
              </label>
              <input
                id="phone-input"
                type="tel"
                value={form.phone}
                onChange={(e) =>
                  setForm((f) => ({ ...f, phone: e.target.value }))
                }
                placeholder="+1 (555) 000-0000"
                className="w-full px-3 py-2.5 rounded-lg bg-surface-2 border border-border text-foreground text-sm focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary placeholder:text-muted transition-colors"
              />
            </div>

            {/* Location */}
            <div>
              <label
                htmlFor="location-input"
                className="block text-sm font-medium text-foreground mb-1.5"
              >
                Location
              </label>
              <input
                id="location-input"
                type="text"
                value={form.location}
                onChange={(e) =>
                  setForm((f) => ({ ...f, location: e.target.value }))
                }
                placeholder="City, Country"
                className="w-full px-3 py-2.5 rounded-lg bg-surface-2 border border-border text-foreground text-sm focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary placeholder:text-muted transition-colors"
              />
            </div>
          </div>

          {/* Bio */}
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label
                htmlFor="bio-input"
                className="text-sm font-medium text-foreground"
              >
                Bio
              </label>
              <span className="text-xs text-muted">{form.bio.length}/160</span>
            </div>
            <textarea
              id="bio-input"
              value={form.bio}
              onChange={(e) =>
                setForm((f) => ({ ...f, bio: e.target.value.slice(0, 160) }))
              }
              placeholder="Tell us a little bit about yourself and your goals..."
              rows={4}
              className="w-full px-3 py-2.5 rounded-lg bg-surface-2 border border-border text-foreground text-sm resize-none min-h-[100px] focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary placeholder:text-muted transition-colors"
            />
          </div>

          {/* Social Links */}
          <div>
            <h3 className="text-sm font-semibold text-foreground mb-3">
              Social Links
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {/* LinkedIn */}
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <LinkedinIcon className="w-4 h-4 text-muted" />
                </div>
                <input
                  id="linkedin"
                  type="text"
                  value={form.linkedinUrl}
                  onChange={(e) =>
                    setForm((f) => ({ ...f, linkedinUrl: e.target.value }))
                  }
                  placeholder="LinkedIn Profile URL"
                  className="w-full pl-10 pr-3 py-2.5 rounded-lg bg-surface-2 border border-border text-foreground text-sm focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary placeholder:text-muted transition-colors"
                />
              </div>

              {/* GitHub */}
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <GithubIcon className="w-4 h-4 text-muted" />
                </div>
                <input
                  id="github"
                  type="text"
                  value={form.githubUrl}
                  onChange={(e) =>
                    setForm((f) => ({ ...f, githubUrl: e.target.value }))
                  }
                  placeholder="GitHub Profile URL"
                  className="w-full pl-10 pr-3 py-2.5 rounded-lg bg-surface-2 border border-border text-foreground text-sm focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary placeholder:text-muted transition-colors"
                />
              </div>

              {/* Website */}
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <Globe className="w-4 h-4 text-muted" />
                </div>
                <input
                  id="website"
                  type="text"
                  value={form.websiteUrl}
                  onChange={(e) =>
                    setForm((f) => ({ ...f, websiteUrl: e.target.value }))
                  }
                  placeholder="Personal Website URL"
                  className="w-full pl-10 pr-3 py-2.5 rounded-lg bg-surface-2 border border-border text-foreground text-sm focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary placeholder:text-muted transition-colors"
                />
              </div>
            </div>
          </div>

          {/* Actions */}
          <div className="flex items-center justify-end gap-3 pt-2 border-t border-border">
            <button
              type="button"
              onClick={onCancel}
              className="px-5 py-2.5 rounded-xl border border-border text-foreground text-sm font-semibold hover:bg-surface-2 transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSaving}
              className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-primary text-white text-sm font-semibold hover:bg-primary/90 transition-colors disabled:opacity-60"
            >
              {isSaving && <Loader2 className="w-4 h-4 animate-spin" />}
              {isSaving ? "Saving..." : "Save Changes"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

// ── Meta ──────────────────────────────────────────────────────────────────────
