// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { afterEach, describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import ResetPassword from "~/routes/reset-password";
import { api } from "~/lib/api";

vi.mock("~/lib/api", () => ({ api: { setNewPassword: vi.fn() } }));
vi.mock("~/lib/toast", () => ({ useToast: () => ({ success: vi.fn() }) }));

function renderPage() {
  return render(<MemoryRouter><ResetPassword /></MemoryRouter>);
}

afterEach(() => {
  sessionStorage.clear();
  vi.clearAllMocks();
});

describe("reset password", () => {
  it("uses theme tokens for the form and its fields", async () => {
    sessionStorage.setItem("pwd_reset_token", "test-token");
    renderPage();
    expect(await screen.findByRole("heading", { name: "Set a new password" })).toHaveClass("text-foreground");
    expect(screen.getByLabelText("New password")).toHaveClass("bg-surface-2", "text-foreground");
    expect(screen.getByLabelText("Confirm password")).toHaveClass("bg-surface-2", "text-foreground");
    expect(screen.getByRole("button", { name: "Set New Password" })).toHaveClass("bg-primary");
  });

  it("uses readable theme tokens for an expired session", async () => {
    renderPage();
    expect(await screen.findByText("Your reset session has expired or is invalid.")).toHaveClass("text-muted");
    expect(screen.getByRole("link", { name: "Request a new reset code" })).toHaveClass("text-foreground");
  });

  it("toggles each password independently without submitting", async () => {
    const user = userEvent.setup();
    sessionStorage.setItem("pwd_reset_token", "test-token");
    renderPage();
    const password = await screen.findByLabelText("New password");
    const confirmation = screen.getByLabelText("Confirm password");
    await user.type(password, "example123");
    await user.type(confirmation, "example123");
    await user.click(screen.getByRole("button", { name: "Show new password" }));
    expect(password).toHaveAttribute("type", "text");
    expect(confirmation).toHaveAttribute("type", "password");
    await user.click(screen.getByRole("button", { name: "Show confirm password" }));
    expect(confirmation).toHaveAttribute("type", "text");
    await user.click(screen.getByRole("button", { name: "Hide new password" }));
    expect(password).toHaveAttribute("type", "password");
    expect(password).toHaveValue("example123");
    expect(api.setNewPassword).not.toHaveBeenCalled();
  });

  it("keeps the existing password validation", async () => {
    const user = userEvent.setup();
    sessionStorage.setItem("pwd_reset_token", "test-token");
    renderPage();
    await user.type(await screen.findByPlaceholderText("At least 6 characters"), "short");
    await user.type(screen.getByPlaceholderText("Repeat your new password"), "short");
    await user.click(screen.getByRole("button", { name: "Set New Password" }));
    expect(screen.getByText("Password must be at least 6 characters.")).toBeInTheDocument();
    expect(api.setNewPassword).not.toHaveBeenCalled();
  });
});
