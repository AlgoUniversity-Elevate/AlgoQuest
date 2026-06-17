import type { ReactNode } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { AuthModal } from "../AuthModal";

vi.mock("~/components/ui", () => ({
  Modal: ({
    isOpen,
    onClose,
    children,
  }: {
    isOpen: boolean;
    onClose: () => void;
    children: ReactNode;
  }) =>
    isOpen ? (
      <div>
        <button onClick={onClose}>close</button>
        {children}
      </div>
    ) : null,
}));

vi.mock("../LoginForm", () => ({
  LoginForm: ({
    onSuccess,
    onSwitchToSignup,
  }: {
    onSuccess: () => void;
    onSwitchToSignup: () => void;
  }) => (
    <div>
      <p>Login Form</p>
      <button onClick={onSwitchToSignup}>switch to signup</button>
      <button onClick={onSuccess}>login success</button>
    </div>
  ),
}));

vi.mock("../SignupForm", () => ({
  SignupForm: ({
    onSuccess,
    onSwitchToLogin,
  }: {
    onSuccess: () => void;
    onSwitchToLogin: () => void;
  }) => (
    <div>
      <p>Signup Form</p>
      <button onClick={onSwitchToLogin}>switch to login</button>
      <button onClick={onSuccess}>signup success</button>
    </div>
  ),
}));

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

describe("AuthModal", () => {
  it("switches between login and signup and closes on success", async () => {
    const user = userEvent.setup();
    const onClose = vi.fn();

    render(<AuthModal isOpen onClose={onClose} />);

    expect(screen.getByText("Login Form")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Sign Up" }));
    expect(screen.getByText("Signup Form")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "signup success" }));
    expect(onClose).toHaveBeenCalledTimes(1);
  });
});
