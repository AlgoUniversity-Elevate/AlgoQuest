import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { LoginForm } from "~/components/auth/LoginForm";
import { AuthProvider } from "~/lib/auth";
import { ToastProvider } from "~/lib/toast";
import { Toaster } from "~/components/ui/Toast";

// ── Mocks ────────────────────────────────────────────────────────────────────

vi.mock("~/lib/api", () => ({
  api: {
    getCurrentUser: vi.fn().mockRejectedValue(new Error("No token")),
    login: vi.fn(),
    requestLoginOtp: vi.fn(),
    verifyLoginOtp: vi.fn(),
    logout: vi.fn(),
    signup: vi.fn(),
  },
  ApiError: class ApiError extends Error {
    status: number;
    code: string;
    data: Record<string, unknown>;
    constructor(message: string, status: number, code: string, data = {}) {
      super(message);
      this.status = status;
      this.code = code;
      this.data = data;
    }
  },
}));

vi.mock("~/lib/device", () => ({
  getDeviceIdentity: vi.fn().mockResolvedValue({
    deviceUuid: "uuid-123",
    fingerprintHash: "hash-abc",
  }),
}));

vi.mock("~/lib/analytics", () => ({
  AnalyticsEvent: { AUTH_SUBMITTED: "auth_submitted", AUTH_FAILED: "auth_failed" },
  track: vi.fn(),
}));

vi.mock("~/components/auth/DeviceBlockedModal", () => ({
  DeviceBlockedModal: ({ isOpen }: { isOpen: boolean }) =>
    isOpen ? <div data-testid="device-blocked-modal" /> : null,
}));

import { api, ApiError } from "~/lib/api";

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

// ── Tests ─────────────────────────────────────────────────────────────────────

describe("LoginForm", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
    vi.mocked(api.getCurrentUser).mockRejectedValue(new Error("No token"));
  });

  it("renders email and password fields", () => {
    render(<Wrapper><LoginForm /></Wrapper>);
    expect(screen.getByText(/^Email$/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText("you@example.com")).toBeInTheDocument();
    expect(document.querySelector("input[type='password']")).toBeInTheDocument();
  });

  it("renders Sign In submit button", () => {
    render(<Wrapper><LoginForm /></Wrapper>);
    expect(screen.getByRole("button", { name: /sign in/i })).toBeInTheDocument();
  });

  it("renders 'Forgot password?' link", () => {
    render(<Wrapper><LoginForm /></Wrapper>);
    expect(screen.getByRole("link", { name: /forgot password/i })).toBeInTheDocument();
  });

  it("calls login on form submit with correct credentials", async () => {
    const user = userEvent.setup();
    const onSuccess = vi.fn();
    vi.mocked(api.login).mockResolvedValue({
      user: { id: "1", email: "a@b.com", name: "A", phone: "", avatar: "" },
      token: "tok",
    });
    render(<Wrapper><LoginForm onSuccess={onSuccess} /></Wrapper>);

    await user.type(screen.getByPlaceholderText("you@example.com"), "a@b.com");
    await user.type(document.querySelector("input[type='password']")!, "password123");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() => expect(onSuccess).toHaveBeenCalledTimes(1));
    expect(api.login).toHaveBeenCalledWith("a@b.com", "password123", "uuid-123", "hash-abc");
  });

  it("shows error toast on login failure", async () => {
    const user = userEvent.setup();
    vi.mocked(api.login).mockRejectedValue(new Error("Invalid credentials"));
    render(<Wrapper><LoginForm /></Wrapper>);

    await user.type(screen.getByPlaceholderText("you@example.com"), "a@b.com");
    await user.type(document.querySelector("input[type='password']")!, "wrong");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() =>
      expect(screen.getByText("Invalid credentials")).toBeInTheDocument()
    );
  });

  it("shows DeviceBlockedModal on DEVICE_MISMATCH error code", async () => {
    const user = userEvent.setup();
    vi.mocked(api.login).mockRejectedValue(
      new ApiError("device mismatch", 403, "DEVICE_MISMATCH", {
        support_email: "support@example.com",
        can_submit_transfer_request: true,
        transfer_ticket: "ticket-xyz",
      })
    );
    render(<Wrapper><LoginForm /></Wrapper>);

    await user.type(screen.getByPlaceholderText("you@example.com"), "a@b.com");
    await user.type(document.querySelector("input[type='password']")!, "pass");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() =>
      expect(screen.getByTestId("device-blocked-modal")).toBeInTheDocument()
    );
  });

  it("switches to OTP mode when 'Use a one-time code' is clicked", async () => {
    const user = userEvent.setup();
    render(<Wrapper><LoginForm /></Wrapper>);

    const otpButton = screen.getByRole("button", { name: /one-time code/i });
    await user.click(otpButton);
    expect(screen.getByRole("button", { name: /send code/i })).toBeInTheDocument();
  });

  it("sends OTP when 'Send code' is clicked in OTP mode", async () => {
    const user = userEvent.setup();
    vi.mocked(api.requestLoginOtp).mockResolvedValue({ message: "Code sent" });
    render(<Wrapper><LoginForm /></Wrapper>);

    await user.click(screen.getByRole("button", { name: /one-time code/i }));
    await user.type(screen.getByPlaceholderText("you@example.com"), "a@b.com");
    await user.click(screen.getByRole("button", { name: /send code/i }));

    await waitFor(() => expect(api.requestLoginOtp).toHaveBeenCalledWith("a@b.com"));
  });

  it("renders Sign up link", () => {
    render(<Wrapper><LoginForm /></Wrapper>);
    expect(screen.getByRole("button", { name: /sign up/i })).toBeInTheDocument();
  });

  it("calls onSwitchToSignup when 'Sign up' is clicked", async () => {
    const user = userEvent.setup();
    const onSwitch = vi.fn();
    render(<Wrapper><LoginForm onSwitchToSignup={onSwitch} /></Wrapper>);

    await user.click(screen.getByRole("button", { name: /sign up/i }));
    expect(onSwitch).toHaveBeenCalledTimes(1);
  });

  it("trims and lowercases email on password login without modifying password", async () => {
    const user = userEvent.setup();
    const onSuccess = vi.fn();
    vi.mocked(api.login).mockResolvedValue({
      user: { id: "1", email: "ada@school.com", name: "Ada", phone: "", avatar: "" },
      token: "tok",
    });
    render(<Wrapper><LoginForm onSuccess={onSuccess} /></Wrapper>);

    await user.type(screen.getByPlaceholderText("you@example.com"), " Ada@School.com ");
    await user.type(document.querySelector("input[type='password']")!, " MyPass!123 ");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() => expect(onSuccess).toHaveBeenCalledTimes(1));
    expect(api.login).toHaveBeenCalledWith("ada@school.com", " MyPass!123 ", "uuid-123", "hash-abc");
  });

  it("trims and lowercases email for OTP request and verification", async () => {
    const user = userEvent.setup();
    const onSuccess = vi.fn();
    vi.mocked(api.requestLoginOtp).mockResolvedValue({ message: "Code sent" });
    vi.mocked(api.verifyLoginOtp).mockResolvedValue({
      user: { id: "1", email: "ada@school.com", name: "Ada", phone: "", avatar: "" },
      token: "tok",
    });
    render(<Wrapper><LoginForm onSuccess={onSuccess} /></Wrapper>);

    await user.click(screen.getByRole("button", { name: /one-time code/i }));
    await user.type(screen.getByPlaceholderText("you@example.com"), " Ada@School.com ");
    await user.click(screen.getByRole("button", { name: /send code/i }));

    await waitFor(() => expect(api.requestLoginOtp).toHaveBeenCalledWith("ada@school.com"));

    await user.type(screen.getByPlaceholderText("6-digit code"), "123456");
    await user.click(screen.getByRole("button", { name: /verify & sign in/i }));

    await waitFor(() => expect(onSuccess).toHaveBeenCalledTimes(1));
    expect(api.verifyLoginOtp).toHaveBeenCalledWith("ada@school.com", "123456", "uuid-123", "hash-abc");
  });
});
