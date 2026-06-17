import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { LessonChecklist } from "../LessonChecklist";

const apiMocks = vi.hoisted(() => ({
  getLessonChecklist: vi.fn(),
  updateLessonChecklist: vi.fn(),
}));

vi.mock("~/lib/api", () => ({
  api: {
    getLessonChecklist: apiMocks.getLessonChecklist,
    updateLessonChecklist: apiMocks.updateLessonChecklist,
  },
}));

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

beforeEach(() => {
  apiMocks.getLessonChecklist.mockResolvedValue({
    lessonId: 42,
    checklist: {
      videoCompleted: false,
      notesCompleted: true,
      mcqCompleted: null,
      assignmentCompleted: null,
    },
    completedCount: 1,
    totalCount: 2,
    lessonComplete: false,
  });

  apiMocks.updateLessonChecklist.mockResolvedValue({
    lessonId: 42,
    checklist: {
      videoCompleted: true,
      notesCompleted: true,
      mcqCompleted: null,
      assignmentCompleted: null,
    },
    completedCount: 2,
    totalCount: 2,
    lessonComplete: true,
  });
});

describe("LessonChecklist", () => {
  it("loads the checklist and marks a task complete", async () => {
    const user = userEvent.setup();
    const onComplete = vi.fn();

    render(<LessonChecklist lessonId={42} onComplete={onComplete} />);

    expect(await screen.findByText("Lesson Progress")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /watch the video/i }));

    expect(apiMocks.updateLessonChecklist).toHaveBeenCalledWith(
      42,
      "video",
      true,
    );
    expect(
      await screen.findByText(/lesson completed successfully/i),
    ).toBeInTheDocument();
    expect(onComplete).toHaveBeenCalledTimes(1);
  });
});
