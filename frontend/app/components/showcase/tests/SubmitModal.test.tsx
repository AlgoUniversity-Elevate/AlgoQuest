import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { SubmitModal } from "../SubmitModal";

const authState = vi.hoisted(() => ({
  user: {
    name: "Ada Lovelace",
  },
}));

const apiMocks = vi.hoisted(() => ({
  submitShowcaseProject: vi.fn(),
}));

vi.mock("~/lib/auth", () => ({
  useAuth: () => authState,
}));

vi.mock("~/lib/api", () => ({
  api: {
    submitShowcaseProject: apiMocks.submitShowcaseProject,
  },
}));

vi.mock("framer-motion", () => ({
  motion: {
    div: ({ children, ...props }: any) => <div {...props}>{children}</div>,
  },
}));

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

beforeEach(() => {
  apiMocks.submitShowcaseProject.mockResolvedValue({ message: "ok", id: 1 });
});

describe("SubmitModal", () => {
  it("adds technologies and submits the project", async () => {
    const user = userEvent.setup();
    const onClose = vi.fn();
    const onSuccess = vi.fn();

    render(<SubmitModal onClose={onClose} onSuccess={onSuccess} />);

    await user.type(screen.getByPlaceholderText("arjunsharma"), "devuser");
    await user.type(
      screen.getByPlaceholderText("https://github.com/username/project"),
      "https://github.com/ada/notes",
    );
    await user.type(screen.getByPlaceholderText("DevConnect"), "Ada Notes");

    const techInput = screen.getByPlaceholderText(
      "React, Node.js, PostgreSQL...",
    );
    await user.type(techInput, "React");
    await user.keyboard("{Enter}");

    expect(screen.getByText("React")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /submit project/i }));

    expect(apiMocks.submitShowcaseProject).toHaveBeenCalledWith(
      expect.objectContaining({
        name: "Ada Lovelace",
        github_id: "devuser",
        project_github_url: "https://github.com/ada/notes",
        project_title: "Ada Notes",
        tech_stack: ["React"],
      }),
    );
    expect(onSuccess).toHaveBeenCalledTimes(1);
    expect(onClose).not.toHaveBeenCalled();
  });
});
