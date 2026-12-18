import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { LevelProgressCard } from "~/components/gamification/LevelProgressCard";
import type { GamificationStats } from "~/lib/api";

const mockGamification: GamificationStats = {
  level: 3,
  levelTitle: "Explorer",
  totalXp: 420,
  currentLevelXp: 300,
  nextLevelXp: 600,
  xpIntoLevel: 120,
  xpToNextLevel: 180,
  progressPercent: 40,
  freezeTokens: 1,
  maxFreezeTokens: 2,
};

describe("LevelProgressCard", () => {
  it("renders full XP, level, progress bar, and freeze token count", () => {
    render(<LevelProgressCard gamification={mockGamification} />);

    expect(screen.getByText("Level 3")).toBeInTheDocument();
    expect(screen.getByText("Explorer")).toBeInTheDocument();
    expect(screen.getByText("420")).toBeInTheDocument();
    expect(screen.getByText(/180 XP to Level 4/i)).toBeInTheDocument();
    expect(screen.getByText("1 / 2")).toBeInTheDocument();
    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "40");
  });

  it("renders compact mode with streak and freeze badges", () => {
    render(<LevelProgressCard gamification={mockGamification} currentStreak={5} compact />);

    expect(screen.getByText("Level 3 · Explorer")).toBeInTheDocument();
    expect(screen.getByText("420 XP")).toBeInTheDocument();
    expect(screen.getByText("5d")).toBeInTheDocument();
    expect(screen.getByText("1/2")).toBeInTheDocument();
  });
});
