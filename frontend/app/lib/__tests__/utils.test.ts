import { describe, it, expect, vi, beforeEach } from "vitest";
import { cn, formatRelativeTime, formatDuration } from "~/lib/utils";

describe("cn()", () => {
  it("joins class names", () => {
    expect(cn("a", "b")).toBe("a b");
  });

  it("handles conditional classes", () => {
    expect(cn("base", false && "skip", "keep")).toBe("base keep");
  });

  it("deduplicates conflicting tailwind classes", () => {
    const result = cn("px-2 px-4");
    expect(result).toBe("px-4");
  });

  it("handles undefined and null gracefully", () => {
    expect(cn("a", undefined, null as unknown as string, "b")).toBe("a b");
  });

  it("returns empty string when no classes provided", () => {
    expect(cn()).toBe("");
  });
});

describe("formatRelativeTime()", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-10-01T12:00:00Z"));
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("returns 'just now' for timestamps within 60 seconds", () => {
    const now = Date.now() - 30_000;
    expect(formatRelativeTime(now)).toBe("just now");
  });

  it("returns minutes ago for 2-59 minutes", () => {
    const twoMinsAgo = Date.now() - 2 * 60 * 1000;
    expect(formatRelativeTime(twoMinsAgo)).toBe("2m ago");
  });

  it("returns hours ago for 1-23 hours", () => {
    const threeHoursAgo = Date.now() - 3 * 60 * 60 * 1000;
    expect(formatRelativeTime(threeHoursAgo)).toBe("3h ago");
  });

  it("returns days ago for 1-29 days", () => {
    const fiveDaysAgo = Date.now() - 5 * 24 * 60 * 60 * 1000;
    expect(formatRelativeTime(fiveDaysAgo)).toBe("5d ago");
  });

  it("returns months ago for 1-11 months", () => {
    const twoMonthsAgo = Date.now() - 65 * 24 * 60 * 60 * 1000;
    expect(formatRelativeTime(twoMonthsAgo)).toBe("2mo ago");
  });

  it("returns years ago for 1+ years", () => {
    const twoYearsAgo = Date.now() - 2 * 365 * 24 * 60 * 60 * 1000;
    expect(formatRelativeTime(twoYearsAgo)).toBe("2y ago");
  });

  it("accepts a Date object", () => {
    const d = new Date(Date.now() - 10_000);
    expect(formatRelativeTime(d)).toBe("just now");
  });

  it("accepts an ISO string", () => {
    const isoString = new Date(Date.now() - 90_000).toISOString();
    expect(formatRelativeTime(isoString)).toBe("1m ago");
  });
});

describe("formatDuration()", () => {
  it("returns seconds for durations < 60s", () => {
    expect(formatDuration(45)).toBe("45s");
  });

  it("returns minutes for durations between 60s and 3600s", () => {
    expect(formatDuration(300)).toBe("5m");
  });

  it("returns hours and minutes for durations >= 3600s", () => {
    expect(formatDuration(3900)).toBe("1h 5m");
  });

  it("returns '0s' for zero", () => {
    expect(formatDuration(0)).toBe("0s");
  });

  it("handles exactly 1 hour", () => {
    expect(formatDuration(3600)).toBe("1h 0m");
  });

  it("handles 90 minutes", () => {
    expect(formatDuration(5400)).toBe("1h 30m");
  });

  it("returns '0s' for NaN", () => {
    expect(formatDuration(NaN)).toBe("0s");
  });

  it("returns '0s' for Infinity", () => {
    expect(formatDuration(Infinity)).toBe("0s");
  });

  it("returns '0s' for negative durations", () => {
    expect(formatDuration(-5)).toBe("0s");
  });
});
