// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { createMemoryRouter, RouterProvider } from "react-router";
import CurriculumPage from "~/routes/cohort.$slug.curriculum";
import SignIn from "~/routes/signin";

const auth = vi.hoisted(() => ({ user: null, isAuthenticated: false, isLoading: false }));

vi.mock("~/lib/auth", () => ({ useAuth: () => auth }));

vi.mock("~/lib/api", () => ({
  api: {
    getCurriculum: vi.fn(() => new Promise(() => {})),
    getBookmarks: vi.fn(() => new Promise(() => {})),
    getRecentLessons: vi.fn(() => new Promise(() => {})),
  },
}));

vi.mock("~/lib/analytics", () => ({ AnalyticsEvent: {}, track: vi.fn() }));

vi.mock("~/components/auth", () => ({
  LoginForm: ({ onSuccess }: { onSuccess: () => void }) => (
    <button
      onClick={() => {
        auth.isAuthenticated = true;
        onSuccess();
      }}
    >
      Sign in
    </button>
  ),
}));

describe("curriculum sign-in redirect", () => {
  beforeEach(() => {
    auth.isAuthenticated = false;
  });

  it.each([
    ["a lesson", "/cohort/some-slug/curriculum?lesson=12"],
    ["a lesson and timestamp", "/cohort/some-slug/curriculum?lesson=12&t=95"],
    ["no query string", "/cohort/some-slug/curriculum"],
  ])("returns to the same URL after sign-in with %s", async (_name, url) => {
    const router = createMemoryRouter(
      [
        { path: "/cohort/:slug/curriculum", element: <CurriculumPage /> },
        { path: "/signin", element: <SignIn /> },
      ],
      { initialEntries: [url] },
    );
    render(<RouterProvider router={router} />);

    await userEvent.click(await screen.findByRole("button", { name: "Sign in" }));

    await waitFor(() => {
      const { pathname, search } = router.state.location;
      expect(pathname + search).toBe(url);
    });
  });
});
