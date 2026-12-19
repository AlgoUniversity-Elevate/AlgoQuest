import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { activeTranscriptEntry, formatTranscriptTime, VideoTranscript } from "~/components/curriculum/VideoTranscript";

const entries = [
  { start: 1.25, end: 3.5, text: "Binary search" },
  { start: 4, end: 6, text: "Graphs" },
];

afterEach(() => vi.useRealTimers());

describe("VideoTranscript", () => {
  it("formats times and respects cue boundaries", () => {
    expect(formatTranscriptTime(3723)).toBe("1:02:03");
    expect(activeTranscriptEntry(entries, 3.5)).toBe(-1);
    expect(activeTranscriptEntry(entries, 4)).toBe(1);
  });

  it("highlights the most recently started cue when captions overlap", () => {
    const overlapping = [
      { start: 1, end: 5, text: "First" },
      { start: 3, end: 6, text: "Second" },
    ];
    expect(activeTranscriptEntry(overlapping, 3.5)).toBe(1);
    expect(activeTranscriptEntry(overlapping, 2)).toBe(0);
  });

  it("updates on playback and manual seeking, and seeks on click", () => {
    vi.useFakeTimers();
    let time = 2;
    const seek = vi.fn();
    render(<VideoTranscript entries={entries} getCurrentTime={() => time} onSeek={seek} />);
    expect(screen.getByRole("button", { name: /Binary search/ })).toHaveAttribute("aria-current", "true");
    time = 4.5;
    act(() => vi.advanceTimersByTime(250));
    expect(screen.getByRole("button", { name: /Graphs/ })).toHaveAttribute("aria-current", "true");
    fireEvent.click(screen.getByRole("button", { name: /Binary search/ }));
    expect(seek).toHaveBeenCalledWith(1.25);
  });

  it("handles absent transcripts", () => {
    render(<VideoTranscript entries={[]} getCurrentTime={() => 0} onSeek={() => {}} status="unavailable" />);
    expect(screen.getByText(/No transcript available/)).toBeInTheDocument();
  });
});
