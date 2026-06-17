import type { AnchorHTMLAttributes, PropsWithChildren } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { LoginForm } from "../LoginForm";

const mocks = vi.hoisted(() => ({
  login: vi.fn(),
  success: vi.fn(),
  error: vi.fn(),
}));

vi.mock("~/lib/auth", () => ({
  useAuth: () => ({
    login: mocks.login,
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
  mocks.login.mockResolvedValue(undefined);
});

describe("LoginForm", () => {
  it("logs in and toggles password visibility", async () => {
    const user = userEvent.setup();
    const onSuccess = vi.fn();

    render(<LoginForm onSuccess={onSuccess} />);

    await user.type(
      screen.getByPlaceholderText("you@example.com"),
      "alice@example.com",
    );
    await user.type(
      screen.getByPlaceholderText("Enter your password"),
      "secret12",
    );
    await user.click(screen.getByRole("button", { name: /show password/i }));

    expect(screen.getByPlaceholderText("Enter your password")).toHaveAttribute(
      "type",
      "text",
    );

    await user.click(screen.getByRole("button", { name: /sign in/i }));

    expect(mocks.login).toHaveBeenCalledWith("alice@example.com", "secret12");
    expect(mocks.success).toHaveBeenCalledWith("Welcome back!");
    expect(onSuccess).toHaveBeenCalledTimes(1);
  });
});
