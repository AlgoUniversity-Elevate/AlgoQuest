// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import {
  formatSlotTimeRange,
  groupSlotsByLocalDate,
  SESSION_STATUS_META,
  toIsoDate,
  WEEKDAY_LABELS,
} from "~/lib/mentorship";

describe("mentorship helpers", () => {
  it("groups slots by local date preserving order", () => {
    const groups = groupSlotsByLocalDate([
      { start_time: "2026-12-25T10:00:00Z", end_time: "2026-12-25T10:30:00Z", duration_minutes: 30 },
      { start_time: "2026-12-25T10:30:00Z", end_time: "2026-12-25T11:00:00Z", duration_minutes: 30 },
      { start_time: "2026-12-26T10:00:00Z", end_time: "2026-12-26T10:30:00Z", duration_minutes: 30 },
    ]);
    expect(groups).toHaveLength(2);
    expect(groups[0].slots).toHaveLength(2);
    expect(groups[1].slots).toHaveLength(1);
  });

  it("formats slot time ranges and ISO dates", () => {
    const range = formatSlotTimeRange("2026-12-25T10:00:00Z", "2026-12-25T10:30:00Z");
    expect(range).toContain("–");
    expect(toIsoDate(new Date(2026, 11, 25))).toBe("2026-12-25");
  });

  it("defines all 7 weekday labels and all session statuses", () => {
    expect(WEEKDAY_LABELS).toHaveLength(7);
    expect(Object.keys(SESSION_STATUS_META)).toEqual(["scheduled", "completed", "cancelled", "no_show"]);
  });
});
