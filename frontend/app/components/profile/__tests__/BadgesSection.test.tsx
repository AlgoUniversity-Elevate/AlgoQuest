import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { BadgeCard } from "../BadgesSection";

vi.mock("framer-motion", () => ({
  motion: {
    div: ({ children, ...props }: React.HTMLAttributes<HTMLDivElement>) => (
      <div {...props}>{children}</div>
    ),
  },
}));

vi.mock("lucide-react", () => ({
  Check: () => <span data-testid="check-icon" />,
  Lock: () => <span data-testid="lock-icon" />,
}));

describe("BadgeCard", () => {
  it("renders earned badge with name and description", () => {
    render(
      <BadgeCard
        badge={{
          id: "first-step",
          name: "First Step",
          description: "Completed your first lesson",
          icon: "award",
          earned: true,
          earned_at: "2026-01-01T00:00:00Z",
        }}
        index={0}
      />
    );

    expect(screen.getByText("First Step")).toBeInTheDocument();
    expect(screen.getByText("Completed your first lesson")).toBeInTheDocument();
  });

  it("renders locked badge with lock icon", () => {
    render(
      <BadgeCard
        badge={{
          id: "half-way-there",
          name: "Half Way There",
          description: "Reach 50% progress",
          icon: "award",
          earned: false,
          earned_at: null,
        }}
        index={1}
      />
    );

    expect(screen.getByText("Half Way There")).toBeInTheDocument();
    expect(screen.getByTestId("lock-icon")).toBeInTheDocument();
  });
});
