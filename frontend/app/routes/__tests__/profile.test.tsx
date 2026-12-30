import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Settings } from "../profile";
import { ToastProvider } from "~/lib/toast";
import type { ProfileData } from "~/lib/api";

vi.mock("~/lib/api", () => ({
  api: {
    updateProfile: vi.fn(),
  },
}));

vi.mock("~/lib/analytics", () => ({
  AnalyticsEvent: { PROFILE_UPDATED: "profile_updated" },
  track: vi.fn(),
}));

import { api } from "~/lib/api";

function makeProfile(name = "Ada Lovelace"): ProfileData {
  return {
    user: {
      id: "user-1",
      name,
      email: "ada@example.com",
      avatar: null,
      phone: "",
      location: "",
      bio: "",
      linkedinUrl: "",
      githubUrl: "",
      websiteUrl: "",
      role: "student",
      createdAt: "2026-01-01T00:00:00Z",
    },
    enrollments: [],
    stats: {
      coursesEnrolled: 0,
      lessonsCompleted: 0,
      totalStreakDays: 0,
      badgesUnlocked: 0,
    },
    badges: [],
  } as unknown as ProfileData;
}

describe("Settings profile name validation", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("blocks saving a name of spaces without calling updateProfile", async () => {
    const user = userEvent.setup();
    const onSaved = vi.fn();

    render(
      <ToastProvider>
        <Settings
          profile={makeProfile("Ada")}
          onSaved={onSaved}
          onCancel={vi.fn()}
        />
      </ToastProvider>
    );

    const input = screen.getByLabelText(/full name/i);
    await user.clear(input);
    await user.type(input, "   ");
    await user.click(screen.getByRole("button", { name: /save changes/i }));

    expect(api.updateProfile).not.toHaveBeenCalled();
    expect(onSaved).not.toHaveBeenCalled();
    expect(screen.getByRole("alert")).toHaveTextContent(/blank/i);
  });

  it('trims surrounding spaces and saves "  Ada  " as "Ada"', async () => {
    const user = userEvent.setup();
    const onSaved = vi.fn();
    const updatedUser = { ...makeProfile("Ada").user, name: "Ada" };
    vi.mocked(api.updateProfile).mockResolvedValue({ user: updatedUser } as never);

    render(
      <ToastProvider>
        <Settings
          profile={makeProfile("Old Name")}
          onSaved={onSaved}
          onCancel={vi.fn()}
        />
      </ToastProvider>
    );

    const input = screen.getByLabelText(/full name/i);
    await user.clear(input);
    await user.type(input, "  Ada  ");
    await user.click(screen.getByRole("button", { name: /save changes/i }));

    await waitFor(() => {
      expect(api.updateProfile).toHaveBeenCalledTimes(1);
    });
    expect(api.updateProfile).toHaveBeenCalledWith(
      expect.objectContaining({ name: "Ada" })
    );
    expect(onSaved).toHaveBeenCalledWith(updatedUser);
  });
});
