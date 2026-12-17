import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { NotificationPreferencesSection } from "../NotificationPreferencesSection";

const mockSuccess = vi.fn();
const mockError = vi.fn();

vi.mock("~/lib/toast", () => ({
  useToast: () => ({ success: mockSuccess, error: mockError }),
}));

vi.mock("~/lib/api", () => ({
  api: {
    getNotificationPreferences: vi.fn(),
    updateNotificationPreferences: vi.fn(),
  },
}));

import { api } from "~/lib/api";

const initialPreferences = [
  {
    notificationType: "discussion_reply",
    label: "Discussion replies",
    description: "Notify me when someone replies to my lesson discussion post.",
    inAppEnabled: true,
    emailEnabled: true,
    pushEnabled: false,
    whatsappEnabled: false,
  },
];

describe("NotificationPreferencesSection", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(api.getNotificationPreferences).mockResolvedValue({
      preferences: initialPreferences,
    });
    vi.mocked(api.updateNotificationPreferences).mockResolvedValue({
      preferences: [{ ...initialPreferences[0], emailEnabled: false }],
    });
  });

  it("loads and toggles notification preferences", async () => {
    const user = userEvent.setup();
    render(<NotificationPreferencesSection />);

    expect(await screen.findByText("Discussion replies")).toBeInTheDocument();

    const emailSwitch = screen.getByRole("switch", {
      name: "Discussion replies email notifications",
    });
    expect(emailSwitch).toHaveAttribute("aria-checked", "true");

    await user.click(emailSwitch);

    await waitFor(() => {
      expect(api.updateNotificationPreferences).toHaveBeenCalledWith([
        { notificationType: "discussion_reply", emailEnabled: false },
      ]);
      expect(emailSwitch).toHaveAttribute("aria-checked", "false");
      expect(mockSuccess).toHaveBeenCalledWith(
        "Notification preference updated",
      );
    });
  });
});
