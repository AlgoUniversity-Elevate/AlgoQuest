import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router";
import CohortLeaderboard from "~/routes/cohort.$slug.leaderboard";

const { getLeaderboardMock } = vi.hoisted(() => ({
  getLeaderboardMock: vi.fn(),
}));

vi.mock("~/lib/api", () => ({
  api: {
    getLeaderboard: getLeaderboardMock,
    updateProfile: vi.fn(),
  },
}));

vi.mock("~/lib/auth", () => ({
  useAuth: () => ({ isAuthenticated: true, isLoading: false }),
}));

vi.mock("~/lib/toast", () => ({
  useToast: () => ({ success: vi.fn(), error: vi.fn() }),
}));

vi.mock("~/components/CohortPageNav", () => ({
  CohortPageNav: () => null,
}));

function createLeaderboardResponse(
  scope: "all_time" | "season",
  currentUserScore?: number,
  includeRelativeContext = false,
) {
  const entries = Array.from({ length: 12 }, (_, index) => {
    const rank = index + 1;
    const defaultScore = scope === "season" ? 13 - rank : 120 - rank * 10;
    const score =
      rank === 12 && currentUserScore !== undefined
        ? currentUserScore
        : defaultScore;
    return {
      userId: rank,
      name: `Learner ${rank}`,
      avatar: "",
      rank,
      score,
      seasonalXp: scope === "season" ? score : undefined,
      totalXp: 500,
      level: 4,
      lessonsCompleted: rank,
      currentStreak: 1,
      longestStreak: 1,
      totalActiveDays: 1,
      mcqScore: 0,
      mcqAccuracy: 0,
      isCurrentUser: rank === 12,
      percentile: rank === 12 ? 0 : null,
    };
  });

  const season = {
    id: 1,
    slug: "configured-season",
    name: "Configured season",
    startsAt: "2026-12-01T00:00:00Z",
    endsAt: "2027-01-01T00:00:00Z",
    isActive: true,
  };

  return {
    cohort: { id: 1, name: "Test cohort", slug: "test-cohort", icon: "" },
    scope,
    optedOut: false,
    activeSeason: season,
    seasons: [season],
    totalMembers: entries.length,
    currentUserEntry: entries[11],
    podium: entries.slice(0, 3),
    entries: entries.slice(3),
    page: 1,
    totalPages: 1,
    hasNextPage: false,
    relativeContext: includeRelativeContext
      ? {
          neighbors: [],
          pointsToNextRank: 0,
          pointsToTop10: 0,
          cohortProgress: null,
        }
      : null,
  };
}

function renderLeaderboard() {
  return render(
    <MemoryRouter initialEntries={["/cohort/test-cohort/leaderboard"]}>
      <Routes>
        <Route
          path="/cohort/:slug/leaderboard"
          element={<CohortLeaderboard />}
        />
      </Routes>
    </MemoryRouter>
  );
}

describe("Cohort leaderboard seasonal display", () => {
  beforeEach(() => {
    getLeaderboardMock.mockReset();
    getLeaderboardMock.mockImplementation(
      (_slug: string, _page: number, _perPage: number, options?: { scope?: "all_time" | "season" }) =>
        Promise.resolve(createLeaderboardResponse(options?.scope ?? "all_time"))
    );
  });

  it("shows only ranks four through ten and uses XP for the seasonal personal rank", async () => {
    const user = userEvent.setup();
    renderLeaderboard();

    await screen.findByRole("heading", { name: "Test cohort" });
    await user.click(screen.getByRole("button", { name: /seasonal xp/i }));

    const rankingsHeading = await screen.findByRole("heading", {
      name: /rankings/i,
    });
    const rankingsSection = rankingsHeading.closest("section");
    expect(rankingsSection).not.toBeNull();

    const rankings = within(rankingsSection!);
    expect(rankings.getByText("Learner 4")).toBeInTheDocument();
    expect(rankings.getByText("Learner 10")).toBeInTheDocument();
    expect(rankings.queryByText("Learner 11")).not.toBeInTheDocument();

    expect(screen.getByText("1 XP")).toBeInTheDocument();
    const personalRanking = screen.getByRole("heading", {
      name: "Your Ranking",
    }).closest("section");
    expect(personalRanking).not.toBeNull();
    expect(within(personalRanking!).getByText("#12")).toBeInTheDocument();
  });

  it.each([
    { scope: "all_time" as const, score: 2 },
    { scope: "season" as const, score: 0 },
  ])(
    "does not show relative rank claims for an unranked $scope user",
    async ({ scope, score }) => {
      const user = userEvent.setup();
      getLeaderboardMock.mockImplementation(
        (
          _slug: string,
          _page: number,
          _perPage: number,
          options?: { scope?: "all_time" | "season" },
        ) =>
          Promise.resolve(
            createLeaderboardResponse(
              options?.scope ?? "all_time",
              score,
              true,
            ),
          ),
      );
      renderLeaderboard();

      await screen.findByRole("heading", { name: "Test cohort" });
      if (scope === "season") {
        await user.click(screen.getByRole("button", { name: /seasonal xp/i }));
        await screen.findByText("Seasonal XP earned during the active competition window.");
      }

      expect(screen.queryByText("Next Rank Gap")).not.toBeInTheDocument();
      expect(screen.queryByText("Rank #1")).not.toBeInTheDocument();
      expect(screen.queryByText("Top 10 Gap")).not.toBeInTheDocument();
      expect(screen.queryByText("In Top 10")).not.toBeInTheDocument();
    },
  );

  it("shows relative progress for an eligible all-time user", async () => {
    getLeaderboardMock.mockImplementation(
      (
        _slug: string,
        _page: number,
        _perPage: number,
        options?: { scope?: "all_time" | "season" },
      ) =>
        Promise.resolve(
          createLeaderboardResponse(
            options?.scope ?? "all_time",
            5,
            true,
          ),
        ),
    );
    renderLeaderboard();

    expect(await screen.findByText("Relative Progress")).toBeInTheDocument();
  });
});
