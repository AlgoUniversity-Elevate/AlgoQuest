// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes, useLocation } from "react-router";

vi.mock("~/lib/auth", () => {
  const auth = { user: null, isAuthenticated: true, isLoading: false };
  return { useAuth: () => auth };
});
vi.mock("~/lib/analytics", () => ({ AnalyticsEvent: {}, track: vi.fn() }));
vi.mock("~/hooks/useScreenProtection", () => ({
  useScreenProtection: () => ({ isBlackedOut: false }),
}));
vi.mock("~/hooks/useRecentLessons", () => ({
  useRecentLessons: () => ({ addRecentLesson: vi.fn() }),
}));
vi.mock("~/components/curriculum/WatermarkOverlay", () => ({ WatermarkOverlay: () => null }));
vi.mock("~/components/roadmap/RoadmapView", () => ({ RoadmapView: () => <p>Roadmap view</p> }));
vi.mock("~/components/CohortPageNav", () => ({
  COHORT_TAB_CLASS: { base: "", active: "", inactive: "" },
  CohortPageNav: ({ pageControls }: { pageControls: React.ReactNode }) => <nav>{pageControls}</nav>,
}));
vi.mock("~/lib/api", () => ({
  api: {
    getCurriculum: vi.fn(),
    getBookmarks: vi.fn(),
    getLesson: vi.fn(),
    getLessonNotes: vi.fn(),
    getDiscussion: vi.fn(),
    syncVideoDuration: vi.fn(),
  },
}));

import { api } from "~/lib/api";
import CurriculumPage from "~/routes/cohort.$slug.curriculum";

const lesson = (id: number, title: string, videoUrl: string) => ({
  id,
  title,
  order: id,
  lessonType: "video",
  isFreePreview: false,
  video: { videoUrl },
});

const lessons = [
  lesson(1, "First lesson", "https://youtu.be/first"),
  lesson(2, "Linked lesson", "https://youtu.be/linked"),
  lesson(3, "Hosted lesson", "https://cdn.example.com/hosted.mp4"),
];

const seekTo = vi.fn();
const Player = vi.fn(function (
  this: object,
  _el: HTMLElement,
  options: { events: { onReady: (event: object) => void } },
) {
  const target = { seekTo, getDuration: () => 0, destroy: vi.fn() };
  queueMicrotask(() => options.events.onReady({ target }));
  return target;
});

function CurrentSearch() {
  return <output data-testid="search">{useLocation().search}</output>;
}

async function openCurriculum(search: string, title: string) {
  const view = render(
    <MemoryRouter initialEntries={[`/cohort/dev/curriculum${search}`]}>
      <CurrentSearch />
      <Routes>
        <Route path="/cohort/:slug/curriculum" element={<CurriculumPage />} />
      </Routes>
    </MemoryRouter>,
  );
  await screen.findByRole("heading", { level: 1, name: title });
  return view;
}

describe("Curriculum timestamp links", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.stubGlobal("YT", { Player });
    // jsdom does not implement Element.scrollTo
    Element.prototype.scrollTo = vi.fn();
    vi.mocked(api.getCurriculum).mockResolvedValue({
      cohort: { id: 1, name: "Dev", slug: "dev" },
      isEnrolled: true,
      modules: [{ id: 1, title: "Module", description: "", order: 1, isPublished: true, durationSeconds: 0, batches: [], lessons }],
    } as never);
    vi.mocked(api.getBookmarks).mockResolvedValue({ bookmarks: [] } as never);
    vi.mocked(api.getLesson).mockImplementation(
      async (_slug, id) => ({ lesson: lessons.find((l) => l.id === id) }) as never,
    );
    vi.mocked(api.getLessonNotes).mockResolvedValue({ notes: [] } as never);
    vi.mocked(api.getDiscussion).mockResolvedValue({ posts: [] } as never);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    Reflect.deleteProperty(Element.prototype, "scrollTo");
  });

  it.each([
    ["42", 42],
    ["0", 0],
  ])("starts a YouTube lesson at t=%s", async (t, seconds) => {
    await openCurriculum(`?lesson=2&t=${t}`, "Linked lesson");

    await waitFor(() => expect(seekTo).toHaveBeenCalledExactlyOnceWith(seconds, true));
    expect(Player).toHaveBeenCalledExactlyOnceWith(
      expect.anything(),
      expect.objectContaining({ videoId: "linked" }),
    );
    expect(screen.queryByRole("button", { name: "Play video" })).not.toBeInTheDocument();
    // The page has already rewritten the URL without `t`
    expect(screen.getByTestId("search")).toHaveTextContent("?lesson=2");
  });

  it.each(["", "&t=", "&t=abc", "&t=-5", "&t=12abc", "&t=Infinity"])(
    "just opens the lesson for ?lesson=2%s",
    async (suffix) => {
      await openCurriculum(`?lesson=2${suffix}`, "Linked lesson");

      fireEvent.click(screen.getByRole("button", { name: "Play video" }));
      await waitFor(() => expect(Player).toHaveBeenCalledOnce());
      await Promise.resolve();
      expect(seekTo).not.toHaveBeenCalled();
    },
  );

  it("does not seek the fallback lesson when the linked one is missing", async () => {
    await openCurriculum("?lesson=99&t=42", "First lesson");

    expect(screen.getByRole("button", { name: "Play video" })).toBeInTheDocument();
    expect(Player).not.toHaveBeenCalled();
  });

  it("seeks only once, not when the user comes back to the lesson", async () => {
    await openCurriculum("?lesson=2&t=42", "Linked lesson");
    await waitFor(() => expect(seekTo).toHaveBeenCalledOnce());

    fireEvent.click(screen.getByText("First lesson"));
    await screen.findByRole("heading", { level: 1, name: "First lesson" });
    expect(screen.getByRole("button", { name: "Play video" })).toBeInTheDocument();

    fireEvent.click(screen.getByText("Linked lesson"));
    await screen.findByRole("heading", { level: 1, name: "Linked lesson" });
    expect(screen.getByRole("button", { name: "Play video" })).toBeInTheDocument();
    expect(seekTo).toHaveBeenCalledOnce();
  });

  it("does not seek again after a visit to the roadmap", async () => {
    await openCurriculum("?lesson=2&t=42", "Linked lesson");
    await waitFor(() => expect(seekTo).toHaveBeenCalledOnce());

    fireEvent.click(screen.getByRole("button", { name: "Roadmap" }));
    await screen.findByText("Roadmap view");
    fireEvent.click(screen.getByRole("button", { name: "Course" }));
    await screen.findByRole("heading", { level: 1, name: "Linked lesson" });

    expect(screen.getByRole("button", { name: "Play video" })).toBeInTheDocument();
    expect(seekTo).toHaveBeenCalledOnce();
  });

  it.each([
    ["&t=42", 42],
    ["", 0],
  ])("sets the position of a hosted video for ?lesson=3%s", async (suffix, seconds) => {
    const { container } = await openCurriculum(`?lesson=3${suffix}`, "Hosted lesson");
    const video = container.querySelector("video")!;

    fireEvent.loadedMetadata(video);

    expect(video.currentTime).toBe(seconds);
  });
});
