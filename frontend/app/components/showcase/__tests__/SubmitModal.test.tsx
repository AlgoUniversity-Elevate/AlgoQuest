import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { SubmitModal } from "~/components/showcase/SubmitModal";

vi.mock("motion/react", () => ({
  motion: {
    div: ({ children, ...props }: React.HTMLAttributes<HTMLDivElement>) => (
      <div {...props}>{children}</div>
    ),
  },
  AnimatePresence: ({ children }: { children: React.ReactNode }) => <>{children}</>,
}));

vi.mock("~/lib/auth", () => ({
  useAuth: () => ({
    user: { name: "Anjali Test", email: "anjali@example.com" },
  }),
}));

vi.mock("~/lib/api", () => ({
  api: {
    submitShowcaseProject: vi.fn(),
  },
}));

vi.mock("~/lib/analytics", () => ({
  AnalyticsEvent: { SHOWCASE_SUBMIT_OPENED: "showcase_submit_opened" },
  track: vi.fn(),
}));

import { api } from "~/lib/api";

describe("SubmitModal Component", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders the project submission form with prefilled author name", () => {
    render(<SubmitModal onClose={vi.fn()} onSuccess={vi.fn()} />);

    expect(screen.getByText("Submit Your Project")).toBeInTheDocument();
    expect(screen.getByDisplayValue("Anjali Test")).toBeInTheDocument();
    expect(screen.getByPlaceholderText("https://github.com/username/project")).toBeInTheDocument();
    expect(screen.getByPlaceholderText("DevConnect")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Submit Project/i })).toBeInTheDocument();
  });

  it("allows adding and removing technology tags via comma key", async () => {
    render(<SubmitModal onClose={vi.fn()} onSuccess={vi.fn()} />);

    const techInput = screen.getByPlaceholderText("React, Node.js, PostgreSQL...");
    fireEvent.change(techInput, { target: { value: "TypeScript" } });
    fireEvent.keyDown(techInput, { key: "," });

    expect(screen.getByText("TypeScript")).toBeInTheDocument();

    // Add another tag
    fireEvent.change(techInput, { target: { value: "TailwindCSS" } });
    fireEvent.keyDown(techInput, { key: "," });
    expect(screen.getByText("TailwindCSS")).toBeInTheDocument();

    // Remove first tag
    const removeButtons = screen.getAllByRole("button");
    const removeTsBtn = removeButtons.find((btn) => btn.closest("span")?.textContent?.includes("TypeScript"));
    if (removeTsBtn) {
      fireEvent.click(removeTsBtn);
      expect(screen.queryByText("TypeScript")).not.toBeInTheDocument();
    }
  });

  it("submits the project successfully and invokes onSuccess", async () => {
    const onSuccess = vi.fn();
    vi.mocked(api.submitShowcaseProject).mockResolvedValue({ id: "proj-1" });

    render(<SubmitModal onClose={vi.fn()} onSuccess={onSuccess} />);

    // Fill required inputs
    const githubInput = screen.getByPlaceholderText("arjunsharma");
    fireEvent.change(githubInput, { target: { value: "anjali-dev" } });

    const repoInput = screen.getByPlaceholderText("https://github.com/username/project");
    fireEvent.change(repoInput, { target: { value: "https://github.com/anjali-dev/algoquest" } });

    const titleInput = screen.getByPlaceholderText("DevConnect");
    fireEvent.change(titleInput, { target: { value: "AlgoQuest LMS" } });

    // Add tech stack
    const techInput = screen.getByPlaceholderText("React, Node.js, PostgreSQL...");
    fireEvent.change(techInput, { target: { value: "React" } });
    fireEvent.keyDown(techInput, { key: "," });

    const submitBtn = screen.getByRole("button", { name: /Submit Project/i });
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(api.submitShowcaseProject).toHaveBeenCalledWith(
        expect.objectContaining({
          name: "Anjali Test",
          github_id: "anjali-dev",
          project_github_url: "https://github.com/anjali-dev/algoquest",
          project_title: "AlgoQuest LMS",
          tech_stack: ["React"],
        })
      );
      expect(onSuccess).toHaveBeenCalledTimes(1);
    });
  });

  it("shows error when tech stack is empty on submit", async () => {
    render(<SubmitModal onClose={vi.fn()} onSuccess={vi.fn()} />);

    const githubInput = screen.getByPlaceholderText("arjunsharma");
    fireEvent.change(githubInput, { target: { value: "anjali-dev" } });

    const repoInput = screen.getByPlaceholderText("https://github.com/username/project");
    fireEvent.change(repoInput, { target: { value: "https://github.com/anjali-dev/algoquest" } });

    const titleInput = screen.getByPlaceholderText("DevConnect");
    fireEvent.change(titleInput, { target: { value: "AlgoQuest LMS" } });

    const submitBtn = screen.getByRole("button", { name: /Submit Project/i });
    fireEvent.click(submitBtn);

    expect(screen.getByText("Add at least one technology.")).toBeInTheDocument();
    expect(api.submitShowcaseProject).not.toHaveBeenCalled();
  });
});
