import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { SignupForm } from "~/components/auth/SignupForm";
import { AuthProvider } from "~/lib/auth";
import { ToastProvider } from "~/lib/toast";
import { Toaster } from "~/components/ui/Toast";

vi.mock("~/lib/api", () => ({
  api: {
    getCurrentUser: vi.fn().mockRejectedValue(new Error("No token")),
    signup: vi.fn(),
    login: vi.fn(),
    logout: vi.fn(),
    requestLoginOtp: vi.fn(),
    verifyLoginOtp: vi.fn(),
  },
}));

vi.mock("~/lib/device", () => ({
  getDeviceIdentity: vi.fn().mockResolvedValue({
    deviceUuid: "uuid-test",
    fingerprintHash: "hash-test",
  }),
}));

vi.mock("~/lib/analytics", () => ({
  AnalyticsEvent: { AUTH_SUBMITTED: "auth_submitted", AUTH_FAILED: "auth_failed" },
  track: vi.fn(),
}));

import { api } from "~/lib/api";

function Wrapper({ children }: { children: React.ReactNode }) {
  return (
    <MemoryRouter>
      <ToastProvider>
        <AuthProvider>
          {children}
          <Toaster />
        </AuthProvider>
      </ToastProvider>
    </MemoryRouter>
  );
}

const mockUser = { id: "1", email: "a@b.com", name: "Alice", phone: "", avatar: "" };

describe("SignupForm", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
    vi.mocked(api.getCurrentUser).mockRejectedValue(new Error("No token"));
  });

  it("renders all required fields", () => {
    render(<Wrapper><SignupForm /></Wrapper>);
    expect(screen.getByText(/Full Name/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText("John Doe")).toBeInTheDocument();
    expect(screen.getByPlaceholderText("you@example.com")).toBeInTheDocument();
    expect(screen.getByPlaceholderText("9876543210")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /create account/i })).toBeInTheDocument();
  });

  it("submits with valid data and calls onSuccess", async () => {
    const user = userEvent.setup();
    const onSuccess = vi.fn();
    vi.mocked(api.signup).mockResolvedValue({ user: mockUser, token: "tok" });
    render(<Wrapper><SignupForm onSuccess={onSuccess} /></Wrapper>);

    await user.type(screen.getByPlaceholderText("John Doe"), "Alice");
    await user.type(screen.getByPlaceholderText("you@example.com"), "a@b.com");
    await user.type(screen.getByPlaceholderText("9876543210"), "9876543210");
    const passwordInputs = document.querySelectorAll("input[type='password']");
    await user.type(passwordInputs[0], "securepass");
    await user.type(passwordInputs[1], "securepass");
    await user.click(screen.getByRole("button", { name: /create account/i }));

    await waitFor(() => expect(onSuccess).toHaveBeenCalledTimes(1));
  });

  it("shows error when phone is not 10 digits", async () => {
    const user = userEvent.setup();
    render(<Wrapper><SignupForm /></Wrapper>);

    await user.type(screen.getByPlaceholderText("John Doe"), "Alice");
    await user.type(screen.getByPlaceholderText("you@example.com"), "a@b.com");
    await user.type(screen.getByPlaceholderText("9876543210"), "12345");
    const passwordInputs = document.querySelectorAll("input[type='password']");
    await user.type(passwordInputs[0], "securepass");
    await user.type(passwordInputs[1], "securepass");
    await user.click(screen.getByRole("button", { name: /create account/i }));

    await waitFor(() =>
      expect(screen.getByText(/valid 10-digit phone/i)).toBeInTheDocument()
    );
  });

  it("shows error when passwords do not match", async () => {
    const user = userEvent.setup();
    render(<Wrapper><SignupForm /></Wrapper>);

    await user.type(screen.getByPlaceholderText("John Doe"), "Alice");
    await user.type(screen.getByPlaceholderText("you@example.com"), "a@b.com");
    await user.type(screen.getByPlaceholderText("9876543210"), "9876543210");
    const passwordInputs = document.querySelectorAll("input[type='password']");
    await user.type(passwordInputs[0], "password123");
    await user.type(passwordInputs[1], "differentpass");
    await user.click(screen.getByRole("button", { name: /create account/i }));

    await waitFor(() =>
      expect(screen.getByText(/passwords do not match/i)).toBeInTheDocument()
    );
  });

  it("shows error when password is less than 6 characters", async () => {
    const user = userEvent.setup();
    render(<Wrapper><SignupForm /></Wrapper>);

    await user.type(screen.getByPlaceholderText("John Doe"), "Alice");
    await user.type(screen.getByPlaceholderText("you@example.com"), "a@b.com");
    await user.type(screen.getByPlaceholderText("9876543210"), "9876543210");
    const passwordInputs = document.querySelectorAll("input[type='password']");
    await user.type(passwordInputs[0], "abc");
    await user.type(passwordInputs[1], "abc");
    await user.click(screen.getByRole("button", { name: /create account/i }));

    await waitFor(() =>
      expect(screen.getByText(/at least 6 characters/i)).toBeInTheDocument()
    );
  });

  it("shows error toast when signup API fails", async () => {
    const user = userEvent.setup();
    vi.mocked(api.signup).mockRejectedValue(new Error("Email already exists"));
    render(<Wrapper><SignupForm /></Wrapper>);

    await user.type(screen.getByPlaceholderText("John Doe"), "Alice");
    await user.type(screen.getByPlaceholderText("you@example.com"), "a@b.com");
    await user.type(screen.getByPlaceholderText("9876543210"), "9876543210");
    const passwordInputs = document.querySelectorAll("input[type='password']");
    await user.type(passwordInputs[0], "securepass");
    await user.type(passwordInputs[1], "securepass");
    await user.click(screen.getByRole("button", { name: /create account/i }));

    await waitFor(() =>
      expect(screen.getByText("Email already exists")).toBeInTheDocument()
    );
  });

  it("calls onSwitchToLogin when 'Sign in' link is clicked", async () => {
    const user = userEvent.setup();
    const onSwitch = vi.fn();
    render(<Wrapper><SignupForm onSwitchToLogin={onSwitch} /></Wrapper>);

    const signInButton = screen.getByRole("button", { name: /sign in/i });
    await user.click(signInButton);
    expect(onSwitch).toHaveBeenCalledTimes(1);
  });

  it("forwards ?ref= query parameter to api.signup", async () => {
    const user = userEvent.setup();
    vi.mocked(api.signup).mockResolvedValue({ user: mockUser, token: "tok" });
    render(
      <MemoryRouter initialEntries={["/signup?ref=REF12345"]}>
        <ToastProvider>
          <AuthProvider>
            <SignupForm />
            <Toaster />
          </AuthProvider>
        </ToastProvider>
      </MemoryRouter>
    );

    await user.type(screen.getByPlaceholderText("John Doe"), "Alice");
    await user.type(screen.getByPlaceholderText("you@example.com"), "a@b.com");
    await user.type(screen.getByPlaceholderText("9876543210"), "9876543210");
    const passwordInputs = document.querySelectorAll("input[type='password']");
    await user.type(passwordInputs[0], "securepass");
    await user.type(passwordInputs[1], "securepass");
    await user.click(screen.getByRole("button", { name: /create account/i }));

    await waitFor(() =>
      expect(api.signup).toHaveBeenCalledWith(
        "Alice",
        "a@b.com",
        "9876543210",
        "securepass",
        "uuid-test",
        "hash-test",
        "REF12345"
      )
    );
  });
});
