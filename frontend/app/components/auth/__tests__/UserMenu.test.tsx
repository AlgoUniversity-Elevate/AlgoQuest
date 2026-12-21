import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { UserMenu } from "~/components/auth/UserMenu";
import { AuthProvider } from "~/lib/auth";
import { ToastProvider } from "~/lib/toast";

// ── Mocks ────────────────────────────────────────────────────────────────────

vi.mock("motion/react", () => ({
  motion: {
    div: ({ children, ...props }: React.HTMLAttributes<HTMLDivElement>) => (
      <div {...props}>{children}</div>
    ),
  },
  AnimatePresence: ({ children }: { children: React.ReactNode }) => <>{children}</>,
}));

vi.mock("lucide-react", () => ({
  User: () => <span data-testid="user-icon" />,
  LogOut: () => <span data-testid="logout-icon" />,
  ChevronDown: ({ className }: { className?: string }) => (
    <span data-testid="chevron-down" className={className} />
  ),
  LayoutDashboard: () => <span />,
  Settings: () => <span />,
  Layers: () => <span />,
  Flag: () => <span />,
}));

vi.mock("~/lib/analytics", () => ({
  AnalyticsEvent: {},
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
  ApiError: class ApiError extends Error {},
}));

vi.mock("~/lib/device", () => ({
  getDeviceIdentity: vi.fn().mockResolvedValue({
    deviceUuid: "uuid-test",
    fingerprintHash: "hash-test",
  }),
}));

import { api } from "~/lib/api";

const mockUser = {
  id: "1",
  email: "alice@example.com",
  name: "Alice Doe",
  phone: "",
  avatar: "",
};

function Wrapper({
  initialPath = "/",
  user = mockUser,
}: {
  initialPath?: string;
  user?: typeof mockUser | null;
}) {
  // Seed auth token so AuthProvider picks up the mock user
  if (user) {
    localStorage.setItem("auth_token", "fake-token");
    vi.mocked(api.getCurrentUser).mockResolvedValue({ user });
  } else {
    localStorage.removeItem("auth_token");
    vi.mocked(api.getCurrentUser).mockRejectedValue(new Error("No token"));
  }

  return (
    <MemoryRouter initialEntries={[initialPath]}>
      <ToastProvider>
        <AuthProvider>
          <UserMenu />
        </AuthProvider>
      </ToastProvider>
    </MemoryRouter>
  );
}

// ── Tests ─────────────────────────────────────────────────────────────────────

describe("UserMenu", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
    vi.mocked(api.getCurrentUser).mockRejectedValue(new Error("No token"));
  });

  it("renders nothing when user is not authenticated", async () => {
    render(<Wrapper user={null} />);
    // Wait briefly to ensure no button appears
    await new Promise((r) => setTimeout(r, 50));
    expect(screen.queryByRole("button", { name: /user menu/i })).not.toBeInTheDocument();
  });

  it("renders the trigger button with user name when authenticated", async () => {
    render(<Wrapper />);
    await waitFor(() =>
      expect(
        screen.getByRole("button", { name: /user menu for alice doe/i })
      ).toBeInTheDocument()
    );
  });

  it("shows user name text in the trigger button", async () => {
    render(<Wrapper />);
    await waitFor(() =>
      expect(screen.getByRole("button", { name: /user menu for alice doe/i })).toBeInTheDocument()
    );
    expect(screen.getByText("Alice Doe")).toBeInTheDocument();
  });

  it("opens dropdown menu when trigger button is clicked", async () => {
    const user = userEvent.setup();
    render(<Wrapper />);
    await waitFor(() =>
      expect(
        screen.getByRole("button", { name: /user menu for alice doe/i })
      ).toBeInTheDocument()
    );
    await user.click(screen.getByRole("button", { name: /user menu for alice doe/i }));
    expect(screen.getByRole("menu")).toBeInTheDocument();
  });

  it("dropdown shows user name and email when open", async () => {
    const user = userEvent.setup();
    render(<Wrapper />);
    await waitFor(() =>
      expect(
        screen.getByRole("button", { name: /user menu for alice doe/i })
      ).toBeInTheDocument()
    );
    await user.click(screen.getByRole("button", { name: /user menu for alice doe/i }));
    // Both in trigger and dropdown
    const names = screen.getAllByText("Alice Doe");
    expect(names.length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText("alice@example.com")).toBeInTheDocument();
  });

  it("dropdown contains Dashboard, Showcase, Profile, and Sign out menu items", async () => {
    const user = userEvent.setup();
    render(<Wrapper />);
    await waitFor(() =>
      expect(
        screen.getByRole("button", { name: /user menu for alice doe/i })
      ).toBeInTheDocument()
    );
    await user.click(screen.getByRole("button", { name: /user menu for alice doe/i }));
    expect(screen.getByRole("menuitem", { name: /dashboard/i })).toBeInTheDocument();
    expect(screen.getByRole("menuitem", { name: /showcase/i })).toBeInTheDocument();
    expect(screen.getByRole("menuitem", { name: /profile/i })).toBeInTheDocument();
    expect(screen.getByRole("menuitem", { name: /sign out/i })).toBeInTheDocument();
  });

  it("closes the dropdown when Escape key is pressed", async () => {
    const user = userEvent.setup();
    render(<Wrapper />);
    await waitFor(() =>
      expect(
        screen.getByRole("button", { name: /user menu for alice doe/i })
      ).toBeInTheDocument()
    );
    await user.click(screen.getByRole("button", { name: /user menu for alice doe/i }));
    expect(screen.getByRole("menu")).toBeInTheDocument();
    fireEvent.keyDown(document, { key: "Escape" });
    await waitFor(() =>
      expect(screen.queryByRole("menu")).not.toBeInTheDocument()
    );
  });

  it("closes dropdown when clicking outside", async () => {
    const user = userEvent.setup();
    render(
      <div>
        <div data-testid="outside">Outside</div>
        <Wrapper />
      </div>
    );
    await waitFor(() =>
      expect(
        screen.getByRole("button", { name: /user menu for alice doe/i })
      ).toBeInTheDocument()
    );
    await user.click(screen.getByRole("button", { name: /user menu for alice doe/i }));
    expect(screen.getByRole("menu")).toBeInTheDocument();
    fireEvent.mouseDown(screen.getByTestId("outside"));
    await waitFor(() =>
      expect(screen.queryByRole("menu")).not.toBeInTheDocument()
    );
  });

  it("trigger button has aria-expanded=false when closed", async () => {
    render(<Wrapper />);
    await waitFor(() =>
      expect(
        screen.getByRole("button", { name: /user menu for alice doe/i })
      ).toBeInTheDocument()
    );
    const btn = screen.getByRole("button", { name: /user menu for alice doe/i });
    expect(btn).toHaveAttribute("aria-expanded", "false");
  });

  it("trigger button has aria-expanded=true when open", async () => {
    const user = userEvent.setup();
    render(<Wrapper />);
    await waitFor(() =>
      expect(
        screen.getByRole("button", { name: /user menu for alice doe/i })
      ).toBeInTheDocument()
    );
    const btn = screen.getByRole("button", { name: /user menu for alice doe/i });
    await user.click(btn);
    expect(btn).toHaveAttribute("aria-expanded", "true");
  });

  it("does not show Dashboard link when already on /dashboard", async () => {
    const user = userEvent.setup();
    render(<Wrapper initialPath="/dashboard" />);
    await waitFor(() =>
      expect(
        screen.getByRole("button", { name: /user menu for alice doe/i })
      ).toBeInTheDocument()
    );
    await user.click(screen.getByRole("button", { name: /user menu for alice doe/i }));
    expect(screen.queryByRole("menuitem", { name: /dashboard/i })).not.toBeInTheDocument();
  });

  it("calls logout when Sign out is clicked", async () => {
    const user = userEvent.setup();
    vi.mocked(api.logout).mockResolvedValue(undefined);
    render(<Wrapper />);
    await waitFor(() =>
      expect(
        screen.getByRole("button", { name: /user menu for alice doe/i })
      ).toBeInTheDocument()
    );
    await user.click(screen.getByRole("button", { name: /user menu for alice doe/i }));
    await user.click(screen.getByRole("menuitem", { name: /sign out/i }));
    await waitFor(() => expect(api.logout).toHaveBeenCalledTimes(1));
  });

  it("renders avatar image when user has avatar", async () => {
    const userWithAvatar = { ...mockUser, avatar: "https://example.com/avatar.jpg" };
    vi.mocked(api.getCurrentUser).mockResolvedValue({ user: userWithAvatar });
    localStorage.setItem("auth_token", "fake-token");
    render(
      <MemoryRouter>
        <ToastProvider>
          <AuthProvider>
            <UserMenu />
          </AuthProvider>
        </ToastProvider>
      </MemoryRouter>
    );
    await waitFor(() =>
      expect(screen.getByAltText("Alice Doe")).toBeInTheDocument()
    );
    expect(screen.getByAltText("Alice Doe")).toHaveAttribute(
      "src",
      "https://example.com/avatar.jpg"
    );
  });
});
