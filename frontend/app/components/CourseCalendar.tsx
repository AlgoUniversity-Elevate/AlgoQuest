// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useState } from "react";
import { Link } from "react-router";
import { ChevronLeft, ChevronRight, PlayCircle, FileText, HelpCircle, X } from "lucide-react";
import type { CalendarEvent } from "~/lib/api";

interface Props {
  events: CalendarEvent[];
  cohortSlug: string;
}

const DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const MONTHS = [
  "January", "February", "March", "April", "May", "June",
  "July", "August", "September", "October", "November", "December",
];

function toKey(year: number, month: number, day: number): string {
  return `${year}-${String(month + 1).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
}

function EventIcon({ type }: { type: CalendarEvent["event_type"] }) {
  if (type === "video") return <PlayCircle className="w-3.5 h-3.5 shrink-0 text-primary" />;
  if (type === "notes") return <FileText className="w-3.5 h-3.5 shrink-0 text-blue-400" />;
  return <HelpCircle className="w-3.5 h-3.5 shrink-0 text-amber-400" />;
}

function dotColor(type: CalendarEvent["event_type"]) {
  if (type === "video") return "bg-primary";
  if (type === "notes") return "bg-blue-400";
  return "bg-amber-400";
}

export function CourseCalendar({ events, cohortSlug }: Props) {
  const today = new Date();
  const [year, setYear] = useState(today.getFullYear());
  const [month, setMonth] = useState(today.getMonth());
  const [selectedKey, setSelectedKey] = useState<string | null>(null);

  const byDate = new Map<string, CalendarEvent[]>();
  for (const e of events) {
    const existing = byDate.get(e.date) ?? [];
    existing.push(e);
    byDate.set(e.date, existing);
  }

  const firstDay = new Date(year, month, 1).getDay();
  const daysInMonth = new Date(year, month + 1, 0).getDate();
  const todayKey = toKey(today.getFullYear(), today.getMonth(), today.getDate());

  function prevMonth() {
    if (month === 0) { setMonth(11); setYear(y => y - 1); }
    else setMonth(m => m - 1);
    setSelectedKey(null);
  }
  function nextMonth() {
    if (month === 11) { setMonth(0); setYear(y => y + 1); }
    else setMonth(m => m + 1);
    setSelectedKey(null);
  }

  const cells: (number | null)[] = [
    ...Array(firstDay).fill(null),
    ...Array.from({ length: daysInMonth }, (_, i) => i + 1),
  ];
  while (cells.length % 7 !== 0) cells.push(null);

  const selectedEvents = selectedKey ? (byDate.get(selectedKey) ?? []) : [];

  return (
    <div className="rounded-2xl border border-border bg-surface-1 overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between px-3 sm:px-5 py-4 border-b border-border">
        <h3 className="text-sm font-semibold text-foreground">Calendar</h3>
        <div className="flex items-center gap-1">
          <button
            onClick={prevMonth}
            className="w-7 h-7 flex items-center justify-center rounded-lg hover:bg-surface-2 transition-colors text-muted hover:text-foreground"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>
          <span className="text-xs sm:text-sm font-medium text-foreground min-w-[7rem] sm:min-w-[130px] text-center">
            {MONTHS[month]} {year}
          </span>
          <button
            onClick={nextMonth}
            className="w-7 h-7 flex items-center justify-center rounded-lg hover:bg-surface-2 transition-colors text-muted hover:text-foreground"
          >
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Days of week */}
      <div className="grid grid-cols-7 border-b border-border">
        {DAYS.map(d => (
          <div key={d} className="py-2 text-center text-[10px] font-semibold text-muted uppercase tracking-wider">
            {d}
          </div>
        ))}
      </div>

      {/* Calendar grid */}
      <div className="grid grid-cols-7">
        {cells.map((day, i) => {
          if (!day) {
            return <div key={`empty-${i}`} className="h-10 border-b border-r border-border/40 last:border-r-0" />;
          }
          const key = toKey(year, month, day);
          const dayEvents = byDate.get(key) ?? [];
          const isToday = key === todayKey;
          const isSelected = key === selectedKey;
          const hasEvents = dayEvents.length > 0;
          const types = [...new Set(dayEvents.map(e => e.event_type))];

          return (
            <button
              key={key}
              onClick={() => hasEvents && setSelectedKey(isSelected ? null : key)}
              className={[
                "h-10 flex flex-col items-center justify-center gap-0.5 border-b border-r border-border/40 last:border-r-0 transition-colors",
                hasEvents ? "cursor-pointer hover:bg-surface-2" : "cursor-default",
                isSelected ? "bg-surface-2" : "",
              ].join(" ")}
            >
              <span
                className={[
                  "text-xs font-medium w-7 h-7 flex items-center justify-center rounded-full transition-colors",
                  isToday ? "bg-primary text-white" : "",
                  isSelected && !isToday ? "ring-1 ring-primary text-primary" : "",
                  !isToday && !isSelected && hasEvents ? "text-foreground" : "",
                  !isToday && !isSelected && !hasEvents ? "text-muted" : "",
                ].join(" ")}
              >
                {day}
              </span>
              {types.length > 0 && (
                <div className="flex gap-0.5">
                  {types.map(t => (
                    <span key={t} className={`w-1 h-1 rounded-full ${dotColor(t)}`} />
                  ))}
                </div>
              )}
            </button>
          );
        })}
      </div>

      {/* Selected day events panel */}
      {selectedKey && selectedEvents.length > 0 && (
        <div className="border-t border-border px-5 py-4">
          <div className="flex items-center justify-between mb-3">
            <p className="text-xs font-semibold text-muted uppercase tracking-wider">
              {new Date(selectedKey + "T00:00:00").toLocaleDateString("en-IN", {
                weekday: "long", day: "numeric", month: "long",
              })}
            </p>
            <button
              onClick={() => setSelectedKey(null)}
              className="w-5 h-5 flex items-center justify-center rounded-full hover:bg-surface-2 text-muted hover:text-foreground transition-colors"
            >
              <X className="w-3 h-3" />
            </button>
          </div>
          <div className="space-y-2">
            {selectedEvents.map(e => (
              <Link
                key={e.id}
                to={`/cohort/${cohortSlug}/curriculum?lesson=${e.lesson_id}`}
                className="flex items-center gap-2.5 px-3 py-2.5 rounded-xl bg-surface-2 hover:bg-surface-1 border border-border hover:border-primary/30 transition-all group"
              >
                <EventIcon type={e.event_type} />
                <span className="text-sm text-foreground group-hover:text-primary transition-colors truncate">
                  {e.title}
                </span>
              </Link>
            ))}
          </div>
        </div>
      )}

      {/* Legend */}
      <div className="border-t border-border px-5 py-3 flex items-center gap-4">
        {(["video", "notes", "quiz"] as const).map(t => (
          <div key={t} className="flex items-center gap-1.5">
            <span className={`w-2 h-2 rounded-full ${dotColor(t)}`} />
            <span className="text-[11px] text-muted capitalize">{t}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
