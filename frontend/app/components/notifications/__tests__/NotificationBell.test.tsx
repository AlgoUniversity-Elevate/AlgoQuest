import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { NotificationBell } from "../NotificationBell";

const mockNavigate = vi.fn();

vi.mock("react-router", async () => {
  const actual = await vi.importActual<typeof import("react-router")>("react-router");
  return {
    ...actual,
    useNavigate: () => mockNavigate,
  };
});

vi.mock("motion/react", () => ({
  motion: {
    div: ({ children, ...props }: React.HTMLAttributes<HTMLDivElement>) => (
      <div {...props}>{children}</div>
    ),
  },
  AnimatePresence: ({ children }: { children: React.ReactNode }) => <>{children}</>,
}));

vi.mock("~/lib/auth", () => ({
  useAuth: vi.fn(() => ({ isAuthenticated: true, isLoading: false })),
}));

vi.mock("~/lib/api", () => ({
  api: {
    getUnreadNotificationCount: vi.fn(),
    getNotifications: vi.fn(),
    markNotificationRead: vi.fn(),
    markAllNotificationsRead: vi.fn(),
  },
}));

import { api } from "~/lib/api";
import { useAuth } from "~/lib/auth";

const sampleNotifications = [
  {
    id: 1,
    notificationType: "discussion_reply",
    title: 'Bob replied to your post in "Virtual Nodes"',
    body: "Usually 100 to 200 virtual nodes works well.",
    link: "/cohort/system-design/curriculum?lesson=4&post=10",
    metadata: {},
    isRead: false,
    readAt: null,
    createdAt: new Date().toISOString(),
    actor: { id: 2, name: "Bob", avatar: "" },
  },
  {
    id: 2,
    notificationType: "reminder",
    title: "Keep your streak alive",
    body: "",
    link: "/dashboard",
    metadata: {},
    isRead: true,
    readAt: new Date().toISOString(),
    createdAt: new Date().toISOString(),
    actor: null,
  },
];

describe("NotificationBell", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(useAuth).mockReturnValue({
      user: { id: "1", email: "a@example.com", name: "Alice" },
      isAuthenticated: true,
      isLoading: false,
      login: vi.fn(),
      signup: vi.fn(),
      logout: vi.fn(),
      requestOtp: vi.fn(),
      verifyOtp: vi.fn(),
    });
    vi.mocked(api.getUnreadNotificationCount).mockResolvedValue({ unreadCount: 1 });
    vi.mocked(api.getNotifications).mockResolvedValue({
      notifications: sampleNotifications,
      unreadCount: 1,
      totalCount: 2,
      hasMore: false,
    });
    vi.mocked(api.markNotificationRead).mockResolvedValue({
      notification: { ...sampleNotifications[0], isRead: true },
      unreadCount: 0,
    });
    vi.mocked(api.markAllNotificationsRead).mockResolvedValue({
      markedCount: 1,
      unreadCount: 0,
    });
  });

  it("renders nothing when unauthenticated", () => {
    vi.mocked(useAuth).mockReturnValue({
      user: null,
      isAuthenticated: false,
      isLoading: false,
      login: vi.fn(),
      signup: vi.fn(),
      logout: vi.fn(),
      requestOtp: vi.fn(),
      verifyOtp: vi.fn(),
    });

    const { container } = render(
      <MemoryRouter>
        <NotificationBell />
      </MemoryRouter>,
    );
    expect(container.firstChild).toBeNull();
  });

  it("shows unread badge and opens dropdown on click", async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <NotificationBell />
      </MemoryRouter>,
    );

    const bell = await screen.findByRole("button", { name: "Notifications (1 unread)" });
    expect(screen.getByText("1")).toBeInTheDocument();

    await user.click(bell);

    await waitFor(() => {
      expect(
        screen.getByText('Bob replied to your post in "Virtual Nodes"'),
      ).toBeInTheDocument();
    });
  });

  it("marks notification read and navigates when clicked", async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <NotificationBell />
      </MemoryRouter>,
    );

    const bell = await screen.findByRole("button", { name: "Notifications (1 unread)" });
    await user.click(bell);

    const item = await screen.findByText('Bob replied to your post in "Virtual Nodes"');
    await user.click(item);

    await waitFor(() => {
      expect(api.markNotificationRead).toHaveBeenCalledWith(1);
      expect(mockNavigate).toHaveBeenCalledWith(
        "/cohort/system-design/curriculum?lesson=4&post=10",
      );
    });
  });

  it("marks all notifications read", async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <NotificationBell />
      </MemoryRouter>,
    );

    const bell = await screen.findByRole("button", { name: "Notifications (1 unread)" });
    await user.click(bell);

    const markAllButton = await screen.findByRole("button", { name: /Mark all read/i });
    await user.click(markAllButton);

    await waitFor(() => {
      expect(api.markAllNotificationsRead).toHaveBeenCalledTimes(1);
    });
  });
});
