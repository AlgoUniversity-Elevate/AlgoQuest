import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import NotificationUnsubscribePage from "../notifications.unsubscribe";

vi.mock("~/lib/api", () => ({
  api: {
    unsubscribeNotification: vi.fn(),
  },
}));

import { api } from "~/lib/api";

describe("NotificationUnsubscribePage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("calls unsubscribe API with token and displays confirmation", async () => {
    vi.mocked(api.unsubscribeNotification).mockResolvedValue({
      success: true,
      notificationType: "discussion_reply",
      channel: "email",
      enabled: false,
    });

    render(
      <MemoryRouter initialEntries={["/notifications/unsubscribe?token=abc123"]}>
        <Routes>
          <Route
            path="/notifications/unsubscribe"
            element={<NotificationUnsubscribePage />}
          />
        </Routes>
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(api.unsubscribeNotification).toHaveBeenCalledWith("abc123");
      expect(screen.getByText("You have been unsubscribed")).toBeInTheDocument();
      expect(screen.getByText("discussion reply")).toBeInTheDocument();
    });
  });

  it("displays error when token is invalid", async () => {
    vi.mocked(api.unsubscribeNotification).mockRejectedValue(
      new Error("Invalid or expired unsubscribe token."),
    );

    render(
      <MemoryRouter initialEntries={["/notifications/unsubscribe?token=bad"]}>
        <Routes>
          <Route
            path="/notifications/unsubscribe"
            element={<NotificationUnsubscribePage />}
          />
        </Routes>
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText("Unsubscribe failed")).toBeInTheDocument();
      expect(
        screen.getByText("Invalid or expired unsubscribe token."),
      ).toBeInTheDocument();
    });
  });
});
