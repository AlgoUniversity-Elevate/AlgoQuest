import type { AnchorHTMLAttributes, PropsWithChildren } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { UserMenu } from "../UserMenu";

const authState = vi.hoisted(() => ({
  user: {
    name: "Ada Lovelace",
    email: "ada@example.com",
    avatar: "",
  },
  isLoading: false,
  logout: vi.fn(),
}));

vi.mock("~/lib/auth", () => ({
  useAuth: () => authState,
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
  useLocation: () => ({ pathname: "/some-page", search: "", hash: "", state: null, key: "default" }),
}));

vi.mock("motion/react", () => ({
  AnimatePresence: ({ children }: PropsWithChildren) => <>{children}</>,
  motion: {
    div: ({ children, ...props }: any) => <div {...props}>{children}</div>,
  },
}));

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

beforeEach(() => {
  authState.user = {
    name: "Ada Lovelace",
    email: "ada@example.com",
    avatar: "",
  };
  authState.isLoading = false;
});

describe("UserMenu", () => {
  it("opens the menu and logs out", async () => {
    const user = userEvent.setup();

    render(<UserMenu />);

    await user.click(screen.getByRole("button", { name: /ada lovelace/i }));

    expect(
      screen.getByRole("link", { name: /dashboard/i }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /sign out/i }),
    ).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /sign out/i }));
    expect(authState.logout).toHaveBeenCalledTimes(1);
  });

  it("renders nothing while loading", () => {
    authState.isLoading = true;

    const { container } = render(<UserMenu />);
    expect(container).toBeEmptyDOMElement();
  });
});
