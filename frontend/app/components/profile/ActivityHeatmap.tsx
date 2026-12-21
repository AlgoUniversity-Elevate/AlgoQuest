// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useRef, useState } from "react";
import { Flame, Calendar } from "lucide-react";
import { Card, CardContent } from "~/components/ui";
import type { ProfileData } from "~/lib/api";

function cellColor(count: number) {
  if (count === 0) return "bg-surface-3";
  if (count <= 2) return "bg-red-950";
  if (count <= 4) return "bg-red-900";
  if (count <= 6) return "bg-red-800";
  if (count <= 8) return "bg-red-700";
  if (count <= 10) return "bg-red-600";
  if (count <= 15) return "bg-red-500";
  return "bg-red-400";
}

export function ActivityHeatmap({
  data,
  range,
}: {
  data: { date: string; count: number }[];
  range: "3m" | "6m" | "1y";
}) {
  const countMap: Record<string, number> = {};
  data.forEach((d) => {
    countMap[d.date] = d.count;
  });
  const [tooltip, setTooltip] = useState<{
    x: number;
    y: number;
    text: string;
  } | null>(null);
  const tooltipRef = useRef<HTMLDivElement>(null);
  const today = new Date();
  const start = new Date(today);
  const rangeDays = { "3m": 90, "6m": 180, "1y": 365 };
  const days = rangeDays[range];
  start.setDate(start.getDate() - days - start.getDay());
  const weeks: { date: Date; count: number; future: boolean }[][] = [];
  const cursor = new Date(start);
  const weekCount = Math.ceil((days + 6) / 7);
  while (weeks.length < weekCount) {
    const week: { date: Date; count: number; future: boolean }[] = [];
    for (let d = 0; d < 7; d++) {
      const ds = cursor.toISOString().split("T")[0];
      week.push({
        date: new Date(cursor),
        count: countMap[ds] || 0,
        future: cursor > today,
      });
      cursor.setDate(cursor.getDate() + 1);
    }
    weeks.push(week);
  }
  const monthLabels: { label: string; col: number }[] = [];
  let lastMonth = -1;
  weeks.forEach((week, wi) => {
    const m = week[0].date.getMonth();
    if (m !== lastMonth) {
      monthLabels.push({
        label: week[0].date.toLocaleString("default", { month: "short" }),
        col: wi,
      });
      lastMonth = m;
    }
  });
  const totalActivity = data.reduce((sum, d) => sum + d.count, 0);

  return (
    <>
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-base font-semibold text-foreground">
          Learning Activity
        </h3>
        <span className="text-xs text-muted">
          {totalActivity} contributions in the last{" "}
          {range === "3m" ? "3 months" : range === "6m" ? "6 months" : "year"}
        </span>
      </div>
      <div className="w-full">
        <div className="flex gap-0.5 mb-1 pl-10">
          {weeks.map((_, wi) => {
            const ml = monthLabels.find((m) => m.col === wi);
            return (
              <div
                key={wi}
                className="flex-1 overflow-visible whitespace-nowrap text-[10px] text-muted"
              >
                {ml?.label ?? ""}
              </div>
            );
          })}
        </div>
        <div className="flex gap-0.5">
          <div className="flex flex-col gap-1 w-10 pt-[2px] shrink-0">
            {["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].map((d, i) => (
              <div
                key={d}
                className={`h-3 text-[9px] leading-none text-muted flex items-center justify-end pr-2 ${i % 2 !== 0 ? "" : "opacity-0"}`}
              >
                {d}
              </div>
            ))}
          </div>
          <div className="flex gap-0.5 flex-1">
            {weeks.map((week, wi) => (
              <div key={wi} className="flex flex-col gap-1 flex-1">
                {week.map((day, di) => {
                  const fmt = day.date.toLocaleDateString("en-US", {
                    weekday: "short",
                    month: "short",
                    day: "numeric",
                  });
                  const dateStr = day.date.toISOString().split("T")[0];
                  return (
                    <div
                      key={di}
                      onMouseEnter={(e) => {
                        const rect = (
                          e.currentTarget as HTMLElement
                        ).getBoundingClientRect();
                        const tip =
                          day.count > 0
                            ? `${fmt} — ${day.count} activit${day.count !== 1 ? "ies" : "y"}`
                            : fmt;
                        setTooltip({
                          x: rect.left + rect.width / 2,
                          y: rect.bottom + 8,
                          text: tip,
                        });
                      }}
                      onMouseLeave={() => setTooltip(null)}
                      className={`h-3 rounded-[3px] transition-all cursor-pointer flex-1 min-w-0 ${day.future ? "opacity-0" : cellColor(day.count)} hover:ring-1 hover:ring-primary hover:scale-125`}
                    />
                  );
                })}
              </div>
            ))}
          </div>
        </div>
        <div className="flex items-center gap-1.5 mt-3 justify-end">
          <span className="text-[10px] text-muted mr-0.5">Less</span>
          {[0, 1, 2, 3, 5].map((c) => (
            <div key={c} className={`w-3 h-3 rounded-sm ${cellColor(c)}`} />
          ))}
          <span className="text-[10px] text-muted ml-0.5">More</span>
        </div>
      </div>
      {tooltip && (
        <div
          ref={tooltipRef}
          className="fixed bg-surface-2 border border-border rounded-lg px-3 py-2 text-xs z-50 shadow-2xl pointer-events-none whitespace-nowrap"
          style={{
            left: `${tooltip.x}px`,
            top: `${tooltip.y}px`,
            transform: "translateX(-50%)",
          }}
        >
          <p className="font-semibold text-foreground">{tooltip.text}</p>
        </div>
      )}
    </>
  );
}

// ── Course Progress Card ──────────────────────────────────────────────────────
