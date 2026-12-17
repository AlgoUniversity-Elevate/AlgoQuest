// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useEffect, useState } from "react";
import { Bell, Loader2, Mail } from "lucide-react";
import { api, type NotificationPreference } from "~/lib/api";
import { useToast } from "~/lib/toast";
import { cn } from "~/lib/utils";

type EditableChannelKey = "inAppEnabled" | "emailEnabled";

const CHANNEL_OPTIONS: Array<{
  key: EditableChannelKey;
  label: string;
  ariaSuffix: string;
  Icon: typeof Bell;
}> = [
  {
    key: "inAppEnabled",
    label: "In-App",
    ariaSuffix: "in-app notifications",
    Icon: Bell,
  },
  {
    key: "emailEnabled",
    label: "Email",
    ariaSuffix: "email notifications",
    Icon: Mail,
  },
];

export function NotificationPreferencesSection() {
  const toast = useToast();
  const [preferences, setPreferences] = useState<NotificationPreference[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [savingKey, setSavingKey] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getNotificationPreferences()
      .then((res) => setPreferences(res.preferences))
      .catch(() => setError("Failed to load notification preferences."))
      .finally(() => setIsLoading(false));
  }, []);

  const updateChannelFlag = (
    notificationType: string,
    field: EditableChannelKey,
    value: boolean,
  ) => {
    setPreferences((prev) =>
      prev.map((pref) =>
        pref.notificationType === notificationType
          ? { ...pref, [field]: value }
          : pref,
      ),
    );
  };

  const handleToggle = async (
    notificationType: string,
    field: EditableChannelKey,
    nextValue: boolean,
  ) => {
    const key = `${notificationType}:${field}`;
    setSavingKey(key);
    updateChannelFlag(notificationType, field, nextValue);
    try {
      const res = await api.updateNotificationPreferences([
        { notificationType, [field]: nextValue },
      ]);
      setPreferences(res.preferences);
      toast.success("Notification preference updated");
    } catch {
      updateChannelFlag(notificationType, field, !nextValue);
      toast.error("Failed to update notification preference");
    } finally {
      setSavingKey(null);
    }
  };

  return (
    <div className="rounded-2xl border border-border bg-surface-1 p-6 md:p-8 mt-6">
      <div className="flex items-start gap-3 mb-6">
        <div className="w-9 h-9 rounded-xl bg-primary/10 flex items-center justify-center shrink-0">
          <Bell className="w-4 h-4 text-primary" />
        </div>
        <div>
          <h2 className="text-xl font-bold text-foreground">
            Notification Preferences
          </h2>
          <p className="text-sm text-muted mt-0.5">
            Choose how you want to be notified for activity, reminders, and updates.
          </p>
        </div>
      </div>

      {isLoading ? (
        <div className="flex items-center justify-center py-8 text-muted">
          <Loader2 className="w-5 h-5 animate-spin" />
        </div>
      ) : error ? (
        <p className="text-sm text-red-500">{error}</p>
      ) : (
        <div className="divide-y divide-border">
          {preferences.map((pref) => (
            <div
              key={pref.notificationType}
              className="py-4 first:pt-0 last:pb-0 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
            >
              <div className="min-w-0">
                <p className="text-sm font-semibold text-foreground">
                  {pref.label}
                </p>
                <p className="text-xs text-muted mt-0.5">{pref.description}</p>
              </div>

              <div className="flex flex-wrap items-center gap-2 shrink-0">
                {CHANNEL_OPTIONS.map(({ key, label, ariaSuffix, Icon }) => {
                  const enabled = pref[key];
                  return (
                    <button
                      key={key}
                      type="button"
                      role="switch"
                      aria-checked={enabled}
                      aria-label={`${pref.label} ${ariaSuffix}`}
                      disabled={savingKey === `${pref.notificationType}:${key}`}
                      onClick={() =>
                        handleToggle(pref.notificationType, key, !enabled)
                      }
                      className={cn(
                        "inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors",
                        enabled
                          ? "bg-primary/15 border-primary/40 text-primary"
                          : "bg-surface-2 border-border text-muted hover:text-foreground",
                      )}
                    >
                      <Icon className="w-3.5 h-3.5" />
                      <span>{label}</span>
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
