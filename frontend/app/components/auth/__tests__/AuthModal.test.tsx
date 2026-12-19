import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { AuthModal } from "~/components/auth/AuthModal";
import { ToastProvider } from "~/lib/toast";
import { AuthProvider } from "~/lib/auth";

// ── Mocks ────────────────────────────────────────────────────────────────────

vi.mock("~/lib/analytics", () => ({
  AnalyticsEvent: { AUTH_MODAL_OPENED: "auth_modal_opened", AUTH_SUBMITTED: "auth_submitted", AUTH_FAILED: "auth_failed" },
  track: vi.fn(),
}));

vi.mock("~/lib/api", () => ({
  api: {
    getCurrentUser: vi.fn().mockRejectedValue(new Error("No token")),
    login: vi.fn(),
    logout: vi.fn(),
    signup: vi.fn(),
    requestLoginOtp: vi.fn(),
    verifyLoginOtp: vi.fn(),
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
    deviceUuid: "uuid-test",
    fingerprintHash: "hash-test",
  }),
}));

vi.mock("~/components/auth/DeviceBlockedModal", () => ({
  DeviceBlockedModal: ({ isOpen }: { isOpen: boolean }) =>
    isOpen ? <div data-testid="device-blocked-modal" /> : null,
}));

// Mock motion/react so animations don't block tests
vi.mock("motion/react", () => ({
  motion: {
    div: ({ children, ...props }: React.HTMLAttributes<HTMLDivElement>) => (
      <div {...props}>{children}</div>
    ),
  },
  AnimatePresence: ({ children }: { children: React.ReactNode }) => <>{children}</>,
}));

vi.mock("lucide-react", () => ({
  X: () => <span data-testid="close-icon" />,
  Eye: () => <span data-testid="eye-icon" />,
  EyeOff: () => <span data-testid="eye-off-icon" />,
  Loader2: () => <span data-testid="loader-icon" />,
}));

import { api } from "~/lib/api";

function Wrapper({ children }: { children: React.ReactNode }) {
  return (
    <MemoryRouter>
      <ToastProvider>
        <AuthProvider>{children}</AuthProvider>
      </ToastProvider>
    </MemoryRouter>
  );
}

// ── Tests ─────────────────────────────────────────────────────────────────────

describe("AuthModal", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
    vi.mocked(api.getCurrentUser).mockRejectedValue(new Error("No token"));
  });

  it("does not render content when isOpen is false", () => {
    render(
      <Wrapper>
        <AuthModal isOpen={false} onClose={vi.fn()} />
      </Wrapper>
    );
    expect(screen.queryByText("Sign In")).not.toBeInTheDocument();
    expect(screen.queryByText("Sign Up")).not.toBeInTheDocument();
  });

  it("renders the tab switcher with Sign In and Sign Up tabs when open", () => {
    render(
      <Wrapper>
        <AuthModal isOpen onClose={vi.fn()} />
      </Wrapper>
    );
    expect(screen.getByRole("tab", { name: "Sign In" })).toHaveAttribute("aria-selected", "true");
    expect(screen.getByRole("tab", { name: "Sign Up" })).toHaveAttribute("aria-selected", "false");
  });

  it("defaults to login mode showing LoginForm fields", () => {
    render(
      <Wrapper>
        <AuthModal isOpen onClose={vi.fn()} />
      </Wrapper>
    );
    expect(screen.getByPlaceholderText("you@example.com")).toBeInTheDocument();
    expect(document.querySelector("input[type='password']")).toBeInTheDocument();
  });

  it("shows signup form when initialMode is 'signup'", () => {
    render(
      <Wrapper>
        <AuthModal isOpen onClose={vi.fn()} initialMode="signup" />
      </Wrapper>
    );
    expect(screen.getByPlaceholderText("John Doe")).toBeInTheDocument();
    expect(screen.getByPlaceholderText("9876543210")).toBeInTheDocument();
  });

  it("switches to signup form when Sign Up tab is clicked", async () => {
    const user = userEvent.setup();
    render(
      <Wrapper>
        <AuthModal isOpen onClose={vi.fn()} />
      </Wrapper>
    );
    expect(screen.getByPlaceholderText("you@example.com")).toBeInTheDocument();

    // Click Sign Up tab button
    const signUpTabButton = screen.getByRole("tab", { name: "Sign Up" });
    await user.click(signUpTabButton);

    expect(screen.getByPlaceholderText("John Doe")).toBeInTheDocument();
  });

  it("switches back to login form when Sign In tab is clicked from signup mode", async () => {
    const user = userEvent.setup();
    render(
      <Wrapper>
        <AuthModal isOpen onClose={vi.fn()} initialMode="signup" />
      </Wrapper>
    );
    expect(screen.getByPlaceholderText("John Doe")).toBeInTheDocument();

    const signInTabButton = screen.getByRole("tab", { name: "Sign In" });
    await user.click(signInTabButton);

    expect(screen.getByPlaceholderText("you@example.com")).toBeInTheDocument();
    expect(screen.queryByPlaceholderText("John Doe")).not.toBeInTheDocument();
  });

  it("calls onClose when login succeeds", async () => {
    const user = userEvent.setup();
    const onClose = vi.fn();
    vi.mocked(api.login).mockResolvedValue({
      user: { id: "1", email: "a@b.com", name: "Alice", phone: "", avatar: "" },
      token: "tok",
    });
    render(
      <Wrapper>
        <AuthModal isOpen onClose={onClose} />
      </Wrapper>
    );

    await user.type(screen.getByPlaceholderText("you@example.com"), "a@b.com");
    await user.type(document.querySelector("input[type='password']")!, "pass123");
    // Find the submit Sign In button (not the tab)
    const submitBtn = screen.getAllByRole("button", { name: /sign in/i }).find(
      (btn) => btn.getAttribute("type") === "submit"
    );
    await user.click(submitBtn!);
    await waitFor(() => expect(onClose).toHaveBeenCalledTimes(1));
  });

  it("tracks analytics event when modal opens", async () => {
    const { track } = await import("~/lib/analytics");
    render(
      <Wrapper>
        <AuthModal isOpen onClose={vi.fn()} initialMode="login" />
      </Wrapper>
    );
    expect(track).toHaveBeenCalledWith(
      expect.anything(),
      expect.objectContaining({ initial_mode: "login" })
    );
  });
});
