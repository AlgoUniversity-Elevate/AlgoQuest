// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { WhatToDoTodayWidget } from "~/components/WhatToDoTodayWidget";
import { api } from "~/lib/api";

vi.mock("~/lib/api", async () => {
  const actual = await vi.importActual<typeof import("~/lib/api")>("~/lib/api");
  return {
    ...actual,
    api: {
      ...actual.api,
      getRecommendations: vi.fn(),
    },
  };
});

describe("WhatToDoTodayWidget", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders loading skeleton initially and then shows recommendations", async () => {
    vi.mocked(api.getRecommendations).mockResolvedValueOnce({
      variant: "treatment",
      summary: {
        weakTopicsCount: 1,
        revisionCount: 1,
        nextLessonsCount: 1,
      },
      weakTopics: [
        {
          moduleId: 10,
          moduleTitle: "Dynamic Programming",
          cohortSlug: "dsa",
          cohortName: "DSA Mastery",
          weaknessScore: 65,
          avgQuizScore: 40,
          lessonsCompleted: 1,
          totalLessons: 4,
          reasons: ["Low quiz score (40%)"],
        },
      ],
      revisionQueue: [],
      nextLessons: [],
      whatToDoToday: [
        {
          type: "revision",
          lessonId: 101,
          lessonTitle: "DP Memoization",
          moduleTitle: "Dynamic Programming",
          cohortSlug: "dsa",
          cohortName: "DSA Mastery",
          reason: "Low quiz score (40%)",
          estimatedMinutes: 10,
          url: "/cohort/dsa/curriculum?lesson=101",
        },
        {
          type: "next_lesson",
          lessonId: 102,
          lessonTitle: "DP Tabulation",
          moduleTitle: "Dynamic Programming",
          cohortSlug: "dsa",
          cohortName: "DSA Mastery",
          reason: "Strengthen weak topic: Dynamic Programming",
          estimatedMinutes: 15,
          url: "/cohort/dsa/curriculum?lesson=102",
        },
      ],
    });

    render(
      <MemoryRouter>
        <WhatToDoTodayWidget />
      </MemoryRouter>,
    );

    expect(screen.getByTestId("what-to-do-today-loading")).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByTestId("what-to-do-today-widget")).toBeInTheDocument();
    });

    expect(screen.getByText("What to Do Today")).toBeInTheDocument();
    expect(screen.getByText("Dynamic Programming")).toBeInTheDocument();
    expect(screen.getByText("DP Memoization")).toBeInTheDocument();
    expect(screen.getByText("Revise")).toBeInTheDocument();
    expect(screen.getByText("DP Tabulation")).toBeInTheDocument();
    expect(screen.getByText("Next")).toBeInTheDocument();
  });

  it("renders caught-up state when there are no recommendations", async () => {
    vi.mocked(api.getRecommendations).mockResolvedValueOnce({
      variant: "control",
      summary: {
        weakTopicsCount: 0,
        revisionCount: 0,
        nextLessonsCount: 0,
      },
      weakTopics: [],
      revisionQueue: [],
      nextLessons: [],
      whatToDoToday: [],
    });

    render(
      <MemoryRouter>
        <WhatToDoTodayWidget />
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText(/You are all caught up/i)).toBeInTheDocument();
    });
  });

  it("fails gracefully without crashing when API errors", async () => {
    vi.mocked(api.getRecommendations).mockRejectedValueOnce(new Error("Network error"));

    const { container } = render(
      <MemoryRouter>
        <WhatToDoTodayWidget />
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.queryByTestId("what-to-do-today-loading")).not.toBeInTheDocument();
    });
    expect(container.firstChild).toBeNull();
  });
});
