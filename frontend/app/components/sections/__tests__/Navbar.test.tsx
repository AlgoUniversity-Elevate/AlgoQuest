import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { Navbar } from "~/components/sections/Navbar";
import { ThemeProvider } from "~/lib/theme";
import { AuthProvider } from "~/lib/auth";
import { ToastProvider } from "~/lib/toast";

// ── Mocks ─────────────────────────────────────────────────────────────────────

vi.mock("~/lib/api", () => ({
  api: {
    getCurrentUser: vi.fn().mockRejectedValue(new Error("No token")),
    login: vi.fn(),
    logout: vi.fn(),
    signup: vi.fn(),
    requestLoginOtp: vi.fn(),
    verifyLoginOtp: vi.fn(),
  },
}));

vi.mock("~/lib/device", () => ({
  getDeviceIdentity: vi.fn().mockResolvedValue({
    deviceUuid: "d",
    fingerprintHash: "h",
  }),
}));

vi.mock("~/lib/analytics", () => ({
  AnalyticsEvent: { THEME_CHANGED: "theme_changed" },
  track: vi.fn(),
}));

vi.mock("~/components/GlobalSearch", () => ({
  GlobalSearch: () => <div data-testid="global-search" />,
}));

vi.mock("lucide-react", () => ({
  Sun: () => <span data-testid="sun-icon" />,
  Moon: () => <span data-testid="moon-icon" />,
  Menu: () => <span>Menu</span>,
  X: () => <span>X</span>,
  LogIn: () => <span>LogIn</span>,
  LayoutDashboard: () => null,
  Layers: () => null,
  Settings: () => null,
  LogOut: () => <span>LogOut</span>,
  User: () => <span>UserIcon</span>,
}));

vi.mock("~/components/auth/UserMenu", () => ({
  UserMenu: () => <div data-testid="user-menu" />,
}));

import { api } from "~/lib/api";

const mockUser = { id: "1", email: "user@example.com", name: "Alice", phone: "", avatar: "" };

function Wrapper({
  initialPath = "/",
  props = {},
}: {
  initialPath?: string;
  props?: React.ComponentProps<typeof Navbar>;
}) {
  return (
    <MemoryRouter initialEntries={[initialPath]}>
      <ToastProvider>
        <ThemeProvider>
          <AuthProvider>
            <Navbar {...props} />
          </AuthProvider>
        </ThemeProvider>
      </ToastProvider>
    </MemoryRouter>
  );
}

describe("Navbar", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
    vi.mocked(api.getCurrentUser).mockRejectedValue(new Error("Not logged in"));
  });

  it("renders the AlgoUniversity logo image", async () => {
    render(<Wrapper />);
    await waitFor(() =>
      expect(screen.getByAltText("AlgoUniversity")).toBeInTheDocument()
    );
  });

  it("shows Log in link when unauthenticated", async () => {
    render(<Wrapper />);
    await waitFor(() =>
      expect(screen.getByRole("link", { name: /log in/i })).toBeInTheDocument()
    );
  });

  it("shows UserMenu when authenticated", async () => {
    vi.mocked(api.getCurrentUser).mockResolvedValue({ user: mockUser });
    localStorage.setItem("auth_token", "tok");
    render(<Wrapper />);
    await waitFor(() =>
      expect(screen.getByTestId("user-menu")).toBeInTheDocument()
    );
  });

  it("renders the theme toggle button", async () => {
    render(<Wrapper />);
    await waitFor(() =>
      expect(
        screen.getByRole("button", { name: /switch to (light|dark) theme/i })
      ).toBeInTheDocument()
    );
  });

  it("shows mobile menu when hamburger is clicked", async () => {
    const user = userEvent.setup();
    render(<Wrapper />);
    await waitFor(() =>
      expect(screen.getByRole("button", { name: /open menu/i })).toBeInTheDocument()
    );
    await user.click(screen.getByRole("button", { name: /open menu/i }));
    expect(screen.getByRole("button", { name: /close menu/i })).toBeInTheDocument();
  });

  it("renders main navigation as header landmark", async () => {
    render(<Wrapper />);
    await waitFor(() =>
      expect(screen.getByRole("banner")).toBeInTheDocument()
    );
  });

  it("renders global search component", async () => {
    render(<Wrapper />);
    await waitFor(() =>
      expect(screen.getByTestId("global-search")).toBeInTheDocument()
    );
  });

  it("mobile menu contains Log in link when unauthenticated", async () => {
    const user = userEvent.setup();
    render(<Wrapper />);
    await waitFor(() =>
      expect(screen.getByRole("button", { name: /open menu/i })).toBeInTheDocument()
    );
    await user.click(screen.getByRole("button", { name: /open menu/i }));
    const logInLinks = screen.getAllByRole("link", { name: /log in/i });
    expect(logInLinks.length).toBeGreaterThan(0);
  });

  it("uses static sticky positioning across pages", async () => {
    render(<Wrapper />);
    const header = await screen.findByRole("banner");
    expect(header).toHaveClass("sticky", "top-0");
    expect(header).not.toHaveClass("fixed");
  });

  it("renders promo banner only when showPromoBanner is true", async () => {
    const { rerender } = render(<Wrapper />);
    await waitFor(() =>
      expect(screen.queryByText(/limited seats available/i)).not.toBeInTheDocument()
    );

    rerender(<Wrapper props={{ showPromoBanner: true }} />);
    expect(screen.getByText(/limited seats available/i)).toBeInTheDocument();
  });

  it("renders contextLabel, rightActions, and subNav slots", async () => {
    render(
      <Wrapper
        props={{
          contextLabel: "System Design Cohort",
          rightActions: <span data-testid="right-action">Action</span>,
          subNav: <nav aria-label="Secondary nav">Sub Link</nav>,
        }}
      />
    );
    expect(await screen.findByText("System Design Cohort")).toBeInTheDocument();
    expect(screen.getByTestId("right-action")).toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: "Secondary nav" })).toBeInTheDocument();
  });

  it("invokes onSignInClick when provided instead of linking to /signin", async () => {
    const user = userEvent.setup();
    const onSignInClick = vi.fn();
    render(<Wrapper props={{ onSignInClick }} />);
    const loginBtn = await screen.findByRole("button", { name: /log in/i });
    await user.click(loginBtn);
    expect(onSignInClick).toHaveBeenCalledTimes(1);
  });

  it("closes mobile menu on Escape key", async () => {
    const user = userEvent.setup();
    render(<Wrapper />);
    const openBtn = await screen.findByRole("button", { name: /open menu/i });
    await user.click(openBtn);
    expect(screen.getByRole("button", { name: /close menu/i })).toBeInTheDocument();
    await user.keyboard("{Escape}");
    await waitFor(() =>
      expect(screen.getByRole("button", { name: /open menu/i })).toBeInTheDocument()
    );
  });
});
