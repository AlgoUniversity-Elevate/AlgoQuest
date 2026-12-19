import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { GlobalSearch } from "~/components/GlobalSearch";

const mockNavigate = vi.fn();

vi.mock("react-router", () => ({
  useNavigate: () => mockNavigate,
}));

vi.mock("~/lib/api", () => ({
  fetchSearchIndex: vi.fn(),
}));

vi.mock("~/lib/analytics", () => ({
  AnalyticsEvent: {
    SEARCH_PERFORMED: "search_performed",
    SEARCH_RESULT_CLICKED: "search_result_clicked",
  },
  track: vi.fn(),
}));

import { fetchSearchIndex } from "~/lib/api";
import { track } from "~/lib/analytics";

const mockSearchItems = [
  {
    id: "item-1",
    title: "Introduction to React Hooks",
    moduleTitle: "Frontend Mastery",
    type: "video",
    lessonId: "lesson-1",
    cohortSlug: "dev-season",
  },
  {
    id: "item-2",
    title: "Building REST APIs with Node",
    moduleTitle: "Backend Fundamentals",
    type: "notes",
    lessonId: "lesson-2",
    cohortSlug: "dev-season",
  },
  {
    id: "item-3",
    title: "Binary Search MCQ Quiz",
    moduleTitle: "Algorithms 101",
    type: "mcq",
    lessonId: "lesson-3",
    cohortSlug: "dev-season",
  },
];

describe("GlobalSearch Component", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(fetchSearchIndex).mockResolvedValue({ items: mockSearchItems });
  });

  it("renders search trigger button", () => {
    render(<GlobalSearch />);
    const button = screen.getByRole("button", { name: "Search (Cmd+K)" });
    expect(button).toBeInTheDocument();
  });

  it("opens modal when trigger button is clicked and fetches search index", async () => {
    const user = userEvent.setup();
    render(<GlobalSearch cohortSlug="dev-season" />);

    const button = screen.getByRole("button", { name: "Search (Cmd+K)" });
    await user.click(button);

    expect(screen.getByPlaceholderText("Search lessons, notes, videos...")).toBeInTheDocument();
    expect(fetchSearchIndex).toHaveBeenCalledWith("dev-season");
  });

  it("opens and closes modal using keyboard shortcuts (Cmd+K / Ctrl+K and Escape)", async () => {
    render(<GlobalSearch />);

    fireEvent.keyDown(window, { key: "k", ctrlKey: true });
    expect(screen.getByPlaceholderText("Search lessons, notes, videos...")).toBeInTheDocument();

    fireEvent.keyDown(window, { key: "Escape" });
    expect(screen.queryByPlaceholderText("Search lessons, notes, videos...")).not.toBeInTheDocument();
  });

  it("filters search results based on user input", async () => {
    const user = userEvent.setup();
    render(<GlobalSearch />);

    await user.click(screen.getByRole("button", { name: "Search (Cmd+K)" }));
    await waitFor(() => {
      expect(screen.getByText("Type to start searching...")).toBeInTheDocument();
    });

    const input = screen.getByPlaceholderText("Search lessons, notes, videos...");
    await user.type(input, "Hooks");

    expect(screen.getByText("Introduction to React Hooks")).toBeInTheDocument();
    expect(screen.queryByText("Building REST APIs with Node")).not.toBeInTheDocument();
  });

  it("shows empty state when no results match query", async () => {
    const user = userEvent.setup();
    render(<GlobalSearch />);

    await user.click(screen.getByRole("button", { name: "Search (Cmd+K)" }));
    const input = screen.getByPlaceholderText("Search lessons, notes, videos...");
    await user.type(input, "NonExistentTerm");

    expect(screen.getByText('No results found for "NonExistentTerm"')).toBeInTheDocument();
  });

  it("navigates to lesson and closes modal when result item is clicked", async () => {
    const user = userEvent.setup();
    render(<GlobalSearch cohortSlug="dev-season" />);

    await user.click(screen.getByRole("button", { name: "Search (Cmd+K)" }));
    const input = screen.getByPlaceholderText("Search lessons, notes, videos...");
    await user.type(input, "REST");

    const resultButton = screen.getByRole("button", { name: /Building REST APIs with Node/i });
    await user.click(resultButton);

    expect(track).toHaveBeenCalledWith(
      "search_result_clicked",
      expect.objectContaining({ lesson_id: "lesson-2", result_type: "notes" })
    );
    expect(mockNavigate).toHaveBeenCalledWith("/cohort/dev-season/curriculum?lessonId=lesson-2");
    expect(screen.queryByPlaceholderText("Search lessons, notes, videos...")).not.toBeInTheDocument();
  });

  it("exposes dialog semantics, supports arrow key navigation, and restores focus on close", async () => {
    const user = userEvent.setup();
    render(<GlobalSearch cohortSlug="dev-season" />);

    const trigger = screen.getByRole("button", { name: "Search (Cmd+K)" });
    await user.click(trigger);

    const dialog = screen.getByRole("dialog", { name: "Search course content" });
    expect(dialog).toHaveAttribute("aria-modal", "true");

    const input = screen.getByPlaceholderText("Search lessons, notes, videos...");
    expect(input).toHaveFocus();

    await user.type(input, "React");
    await user.keyboard("{ArrowDown}");
    const firstResult = screen.getByRole("button", { name: /Introduction to React Hooks/i });
    expect(firstResult).toHaveFocus();

    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(trigger).toHaveFocus();
  });
});
