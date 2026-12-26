import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { CtfHeader } from "~/components/ctf/CtfHeader";
import { ThemeProvider } from "~/lib/theme";
import { AuthProvider } from "~/lib/auth";
import { ToastProvider } from "~/lib/toast";

vi.mock("~/components/GlobalSearch", () => ({
  GlobalSearch: () => <div data-testid="global-search" />,
}));

vi.mock("~/components/auth/UserMenu", () => ({
  UserMenu: () => <div data-testid="user-menu" />,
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
}));

describe("CtfHeader", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
  });

  it("renders unified navbar with CTF Arena context and default back link", async () => {
    render(
      <MemoryRouter>
        <ToastProvider>
          <ThemeProvider>
            <AuthProvider>
              <CtfHeader />
            </AuthProvider>
          </ThemeProvider>
        </ToastProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByAltText("AlgoUniversity")).toBeInTheDocument();
    });
    expect(screen.getByRole("banner")).toHaveClass("sticky", "top-0");
    expect(screen.getByRole("link", { name: /home/i })).toHaveAttribute("href", "/");
    expect(screen.getByRole("link", { name: /ctf arena/i })).toHaveAttribute("href", "/ctf");
  });

  it("renders custom backTo, backLabel, and right slot", async () => {
    render(
      <MemoryRouter>
        <ToastProvider>
          <ThemeProvider>
            <AuthProvider>
              <CtfHeader
                backTo="/ctf"
                backLabel="All events"
                right={<span data-testid="ctf-right">Score</span>}
              />
            </AuthProvider>
          </ThemeProvider>
        </ToastProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole("link", { name: /all events/i })).toHaveAttribute("href", "/ctf");
    });
    expect(screen.getByTestId("ctf-right")).toBeInTheDocument();
  });
});
