import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QuestsPanel } from "~/components/gamification/QuestsPanel";

const mockSuccess = vi.fn();
const mockError = vi.fn();

vi.mock("~/lib/toast", () => ({
  useToast: () => ({
    success: mockSuccess,
    error: mockError,
  }),
}));

vi.mock("~/lib/api", () => ({
  api: {
    getQuests: vi.fn(),
    claimQuest: vi.fn(),
  },
}));

import { api, type QuestItem, type QuestsResponse } from "~/lib/api";

const dailyQuest: QuestItem = {
  id: 1,
  questId: 10,
  slug: "daily-1",
  title: "Complete 1 Lesson",
  description: "Finish any lesson today",
  period: "daily",
  metric: "lessons_completed",
  targetValue: 1,
  progressValue: 1,
  xpReward: 25,
  freezeTokenReward: 0,
  periodStart: "2026-12-18",
  periodEnd: "2026-12-18",
  isCompleted: true,
  isClaimed: false,
  canClaim: true,
  completedAt: "2026-12-18T10:00:00Z",
  claimedAt: null,
};

const weeklyQuest: QuestItem = {
  id: 2,
  questId: 11,
  slug: "weekly-1",
  title: "Pass 3 AI Quizzes",
  description: "Score at least 60% on 3 quizzes",
  period: "weekly",
  metric: "ai_quizzes_passed",
  targetValue: 3,
  progressValue: 1,
  xpReward: 100,
  freezeTokenReward: 1,
  periodStart: "2026-12-14",
  periodEnd: "2026-12-20",
  isCompleted: false,
  isClaimed: false,
  canClaim: false,
  completedAt: null,
  claimedAt: null,
};

const mockResponse: QuestsResponse = {
  daily: [dailyQuest],
  weekly: [weeklyQuest],
  dailyResetsAt: "2026-12-19T00:00:00+05:30",
  weeklyResetsAt: "2026-12-21T00:00:00+05:30",
};

describe("QuestsPanel", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("loads quests, switches tabs, and claims a completed quest", async () => {
    const user = userEvent.setup();
    const onRewardClaimed = vi.fn();
    vi.mocked(api.getQuests).mockResolvedValue(mockResponse);
    vi.mocked(api.claimQuest).mockResolvedValue({
      claimed: true,
      alreadyClaimed: false,
      xpAwarded: 25,
      freezeTokensGranted: 0,
      totalXp: 125,
      level: 2,
      leveledUp: true,
      levelInfo: {
        level: 2,
        title: "Apprentice",
        totalXp: 125,
        currentLevelXp: 100,
        nextLevelXp: 300,
        xpIntoLevel: 25,
        xpToNextLevel: 175,
        progressPercent: 12.5,
      },
      quest: { ...dailyQuest, isClaimed: true, canClaim: false, claimedAt: "2026-12-18T11:00:00Z" },
    });

    render(<QuestsPanel onRewardClaimed={onRewardClaimed} />);

    await waitFor(() => {
      expect(screen.getByText("Complete 1 Lesson")).toBeInTheDocument();
    });

    await user.click(screen.getByRole("button", { name: "Claim" }));

    await waitFor(() => {
      expect(api.claimQuest).toHaveBeenCalledWith(1);
      expect(mockSuccess).toHaveBeenCalledWith(expect.stringContaining("+25 XP"));
      expect(onRewardClaimed).toHaveBeenCalledTimes(1);
      expect(screen.getByText("Claimed")).toBeInTheDocument();
    });

    await user.click(screen.getByRole("button", { name: /weekly/i }));
    expect(screen.getByText("Pass 3 AI Quizzes")).toBeInTheDocument();
    expect(screen.getByText("+100 XP")).toBeInTheDocument();
  });

  it("shows error state with retry button on load failure", async () => {
    vi.mocked(api.getQuests).mockRejectedValue(new Error("Network error"));
    render(<QuestsPanel />);

    await waitFor(() => {
      expect(screen.getByText("Network error")).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /Try Again/i })).toBeInTheDocument();
    });
  });
});
