import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import ShowcasePage from "~/routes/showcase";
import { api } from "~/lib/api";

vi.mock("framer-motion", () => ({
  motion: {
    div: ({
      children,
      initial: _initial,
      animate: _animate,
      whileHover: _whileHover,
      transition: _transition,
      ...props
    }: React.HTMLAttributes<HTMLDivElement> & Record<string, unknown>) => (
      <div {...props}>{children}</div>
    ),
  },
  AnimatePresence: ({ children }: { children: React.ReactNode }) => <>{children}</>,
}));

vi.mock("~/lib/auth", () => ({
  useAuth: () => ({ isAuthenticated: false, isLoading: false }),
}));

vi.mock("~/lib/theme", () => ({
  useTheme: () => ({ colorMode: "dark" }),
}));

vi.mock("~/lib/api", () => ({
  api: {
    getShowcaseProjects: vi.fn(),
  },
}));

vi.mock("~/components/showcase/SubmitModal", () => ({
  SubmitModal: () => null,
}));

const projects = Array.from({ length: 3 }, (_, id) => ({
  id,
  name: `Student ${id}`,
  github_id: `student-${id}`,
  project_github_url: `https://github.com/student-${id}/project`,
  tech_stack: ["React"],
  project_title: `Responsive project ${id}`,
  short_description: "Project description",
  demo_video_link: "",
  cohort_name: null,
  cohort_slug: null,
  submitted_at: "2026-01-01",
  feedback: [],
}));

describe("ShowcasePage responsive grid", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(api.getShowcaseProjects).mockResolvedValue({ projects });
  });

  it("uses a single mobile column and only applies spanning at larger breakpoints", async () => {
    const { container } = render(
      <MemoryRouter>
        <ShowcasePage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole("link", { name: /Responsive project 0/ })).toBeInTheDocument();
    });

    const grid = container.querySelector(".grid.grid-cols-1");
    expect(grid).toHaveClass("sm:grid-cols-2", "lg:grid-cols-4");

    const featureCard = screen.getByRole("link", { name: /Responsive project 0/ }).parentElement;
    expect(featureCard).toHaveClass(
      "sm:col-span-2",
      "sm:row-span-2",
      "lg:col-span-2",
      "lg:row-span-2"
    );

    const tallCard = screen.getByRole("link", { name: /Responsive project 2/ }).parentElement;
    expect(tallCard).toHaveClass("lg:row-span-2");
    expect(tallCard).not.toHaveClass("sm:row-span-2");
  });
});
