import type { AnchorHTMLAttributes, PropsWithChildren } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { SignupForm } from "../SignupForm";

const mocks = vi.hoisted(() => ({
  signup: vi.fn(),
  success: vi.fn(),
  error: vi.fn(),
}));

vi.mock("~/lib/auth", () => ({
  useAuth: () => ({
    signup: mocks.signup,
  }),
}));

vi.mock("~/lib/toast", () => ({
  useToast: () => ({
    success: mocks.success,
    error: mocks.error,
  }),
}));

vi.mock("react-router", () => ({
  Link: ({
    to,
    children,
    ...props
  }: PropsWithChildren<{ to: string }> &
    AnchorHTMLAttributes<HTMLAnchorElement>) => (
    <a href={to} {...props}>
      {children}
    </a>
  ),
}));

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

beforeEach(() => {
  mocks.signup.mockResolvedValue(undefined);
});

describe("SignupForm", () => {
  it("blocks invalid phone numbers", async () => {
    const user = userEvent.setup();

    render(<SignupForm />);

    await user.type(screen.getByPlaceholderText("John Doe"), "Ada Lovelace");
    await user.type(
      screen.getByPlaceholderText("you@example.com"),
      "ada@example.com",
    );
    await user.type(screen.getByPlaceholderText("9876543210"), "12345");
    await user.type(
      screen.getByPlaceholderText("At least 6 characters"),
      "secret12",
    );
    await user.type(
      screen.getByPlaceholderText("Confirm your password"),
      "secret12",
    );
    await user.click(screen.getByRole("button", { name: /create account/i }));

    expect(mocks.error).toHaveBeenCalledWith(
      "Please enter a valid 10-digit phone number",
    );
    expect(mocks.signup).not.toHaveBeenCalled();
  });

  it("creates an account and calls onSuccess", async () => {
    const user = userEvent.setup();
    const onSuccess = vi.fn();

    render(<SignupForm onSuccess={onSuccess} />);

    await user.type(screen.getByPlaceholderText("John Doe"), "Ada Lovelace");
    await user.type(
      screen.getByPlaceholderText("you@example.com"),
      "ada@example.com",
    );
    await user.type(screen.getByPlaceholderText("9876543210"), "9876543210");
    await user.type(
      screen.getByPlaceholderText("At least 6 characters"),
      "secret12",
    );
    await user.type(
      screen.getByPlaceholderText("Confirm your password"),
      "secret12",
    );
    await user.click(screen.getByRole("button", { name: /create account/i }));

    expect(mocks.signup).toHaveBeenCalledWith(
      "Ada Lovelace",
      "ada@example.com",
      "9876543210",
      "secret12",
    );
    expect(mocks.success).toHaveBeenCalledWith(
      "Account created! Welcome aboard.",
    );
    expect(onSuccess).toHaveBeenCalledTimes(1);
  });
});
