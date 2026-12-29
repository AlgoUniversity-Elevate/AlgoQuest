// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import type { MentorSlot, MentorSessionStatus } from "~/lib/api";

export const WEEKDAY_LABELS = [
  "Monday",
  "Tuesday",
  "Wednesday",
  "Thursday",
  "Friday",
  "Saturday",
  "Sunday",
] as const;

export const SESSION_STATUS_META: Record<
  MentorSessionStatus,
  { label: string; badgeClass: string }
> = {
  scheduled: {
    label: "Scheduled",
    badgeClass: "bg-primary/15 text-primary border-primary/30",
  },
  completed: {
    label: "Completed",
    badgeClass: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
  },
  cancelled: {
    label: "Cancelled",
    badgeClass: "bg-red-500/15 text-red-400 border-red-500/30",
  },
  no_show: {
    label: "No Show",
    badgeClass: "bg-amber-500/15 text-amber-400 border-amber-500/30",
  },
};

export interface SlotGroup {
  dateKey: string;
  dateLabel: string;
  slots: MentorSlot[];
}

/** Group UTC ISO slots by the viewer's local calendar date. */
export function groupSlotsByLocalDate(slots: MentorSlot[]): SlotGroup[] {
  const map = new Map<string, SlotGroup>();
  for (const slot of slots) {
    const start = new Date(slot.start_time);
    const y = start.getFullYear();
    const m = String(start.getMonth() + 1).padStart(2, "0");
    const d = String(start.getDate()).padStart(2, "0");
    const dateKey = `${y}-${m}-${d}`;
    if (!map.has(dateKey)) {
      map.set(dateKey, {
        dateKey,
        dateLabel: start.toLocaleDateString(undefined, {
          weekday: "short",
          month: "short",
          day: "numeric",
        }),
        slots: [],
      });
    }
    map.get(dateKey)!.slots.push(slot);
  }
  return Array.from(map.values());
}

export function formatSlotTimeRange(startIso: string, endIso: string): string {
  const start = new Date(startIso);
  const end = new Date(endIso);
  const opts: Intl.DateTimeFormatOptions = { hour: "numeric", minute: "2-digit" };
  return `${start.toLocaleTimeString(undefined, opts)} – ${end.toLocaleTimeString(undefined, opts)}`;
}

export function formatSessionDateTime(startIso: string, endIso: string): string {
  const start = new Date(startIso);
  const datePart = start.toLocaleDateString(undefined, {
    weekday: "short",
    month: "short",
    day: "numeric",
    year: "numeric",
  });
  return `${datePart} · ${formatSlotTimeRange(startIso, endIso)}`;
}

export function toIsoDate(date: Date): string {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}
