import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { CohortPageNav } from "~/components/CohortPageNav";
import { ThemeProvider } from "~/lib/theme";
import { AuthProvider } from "~/lib/auth";
import { ToastProvider } from "~/lib/toast";

vi.mock("motion/react", () => ({
  motion: {
    div: ({ children, ...props }: React.HTMLAttributes<HTMLDivElement>) => (
      <div {...props}>{children}</div>
    ),
  },
  AnimatePresence: ({ children }: { children: React.ReactNode }) => <>{children}</>,
}));

vi.mock("~/components/GlobalSearch", () => ({
  GlobalSearch: () => <div data-testid="global-search" />,
}));

vi.mock("~/components/auth/UserMenu", () => ({
  UserMenu: () => <div data-testid="user-menu" />,
}));

vi.mock("~/lib/api", () => ({
  api: {
    getCurrentUser: vi.fn().mockRejectedValue(new Error("No token")),
    login: vi.fn(),
    logout: vi.fn(),
    signup: vi.fn(),
    requestLoginOtp: vi.fn(),
    verifyLoginOtp: vi.fn(),
  },
}));

function renderCohortPageNav(props: Partial<React.ComponentProps<typeof CohortPageNav>> = {}) {
  const defaultProps = {
    slug: "dev-season-2026",
    cohortName: "Dev Season 2026",
    ...props,
  };

  return render(
    <MemoryRouter>
      <ToastProvider>
        <ThemeProvider>
          <AuthProvider>
            <CohortPageNav {...defaultProps} />
          </AuthProvider>
        </ThemeProvider>
      </ToastProvider>
    </MemoryRouter>
  );
}

describe("CohortPageNav Component", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders cohort name, logo, theme toggle, and search", () => {
    renderCohortPageNav();

    expect(screen.getByText("Dev Season 2026")).toBeInTheDocument();
    expect(screen.getByAltText("AlgoUniversity")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /switch to (light|dark) theme/i })).toBeInTheDocument();
    expect(screen.getByTestId("global-search")).toBeInTheDocument();
  });

  it("renders secondary navigation row with Course, Roadmap, Leaderboard tabs by default", () => {
    renderCohortPageNav({ activeTab: "curriculum" });

    expect(screen.getByRole("link", { name: /Back to Hub/i })).toBeInTheDocument();
    
    const courseLink = screen.getByRole("link", { name: /Course/i });
    expect(courseLink).toBeInTheDocument();
    expect(courseLink).toHaveAttribute("aria-current", "page");

    expect(screen.getByRole("link", { name: /Roadmap/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Leaderboard/i })).toBeInTheDocument();
  });

  it("hides page navigation row when showPageNav is false", () => {
    renderCohortPageNav({ showPageNav: false });

    expect(screen.queryByRole("link", { name: /Back to Hub/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Course/i })).not.toBeInTheDocument();
  });

  it("opens Resources dropdown when clicked and lists resource links", async () => {
    const user = userEvent.setup();
    renderCohortPageNav();

    const resourcesButton = screen.getByRole("button", { name: /Resources/i });
    expect(resourcesButton).toHaveAttribute("aria-expanded", "false");

    await user.click(resourcesButton);

    expect(resourcesButton).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByRole("link", { name: /Knowledge Base/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /My Notes/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Bookmarks/i })).toBeInTheDocument();
  });

  it("closes Resources dropdown on Escape key", async () => {
    const user = userEvent.setup();
    renderCohortPageNav();

    const resourcesButton = screen.getByRole("button", { name: /Resources/i });
    await user.click(resourcesButton);
    expect(screen.getByRole("link", { name: /Knowledge Base/i })).toBeInTheDocument();

    fireEvent.keyDown(document, { key: "Escape" });
    await waitFor(() => {
      expect(screen.queryByRole("link", { name: /Knowledge Base/i })).not.toBeInTheDocument();
    });
  });

  it("renders custom pageControls and honors hideNavItems", () => {
    renderCohortPageNav({
      pageControls: <button data-testid="custom-control">Focus Mode</button>,
      hideNavItems: ["roadmap"],
    });

    expect(screen.getByTestId("custom-control")).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Roadmap/i })).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Course/i })).toBeInTheDocument();
  });
});
