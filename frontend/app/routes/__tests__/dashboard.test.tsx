import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import Dashboard from "../dashboard";

const mockUseAuth = vi.fn();

vi.mock("~/lib/auth", () => ({
  useAuth: () => mockUseAuth(),
}));

vi.mock("~/components/vsl", () => ({
  StickyHeader: () => <div data-testid="sticky-header" />,
}));

vi.mock("~/components/ctf/CtfProgressCard", () => ({
  CtfProgressCard: () => null,
}));

vi.mock("~/hooks/useRecentLessons", () => ({
  useRecentLessons: () => ({ recentLessons: [] }),
}));

vi.mock("~/lib/api", () => ({
  api: {
    getEnrollments: vi.fn().mockResolvedValue([]),
    getCohorts: vi.fn().mockResolvedValue([]),
    getBatches: vi.fn().mockResolvedValue([]),
    getProfile: vi.fn().mockResolvedValue(null),
  },
}));

describe("Dashboard greeting", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("greets the user by their first name when present", async () => {
    mockUseAuth.mockReturnValue({
      user: { id: "1", name: "Ada Lovelace", email: "ada@example.com" },
      isAuthenticated: true,
      isLoading: false,
    });

    render(
      <MemoryRouter>
        <Dashboard />
      </MemoryRouter>
    );

    expect(
      await screen.findByRole("heading", { name: "Welcome back, Ada!" })
    ).toBeInTheDocument();
  });

  it('falls back to "there" when the user name is blank', async () => {
    mockUseAuth.mockReturnValue({
      user: { id: "2", name: "   ", email: "blank@example.com" },
      isAuthenticated: true,
      isLoading: false,
    });

    render(
      <MemoryRouter>
        <Dashboard />
      </MemoryRouter>
    );

    expect(
      await screen.findByRole("heading", { name: "Welcome back, there!" })
    ).toBeInTheDocument();
  });
});
