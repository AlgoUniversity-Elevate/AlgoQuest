// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { expect, it, vi } from "vitest";
import BookmarksPage from "../cohort.$slug.bookmarks";
import NotesPage from "../cohort.$slug.notes";

vi.mock("~/lib/auth", () => ({
  useAuth: () => ({ isAuthenticated: true, isLoading: false }),
}));

vi.mock("~/lib/api", () => ({
  api: {
    getBookmarks: vi.fn().mockRejectedValue(new Error("Could not load bookmarks")),
    getNotesDiary: vi.fn().mockRejectedValue(new Error("Could not load notes")),
    getCurriculum: vi.fn().mockResolvedValue({ cohort: { name: "Sample cohort" } }),
  },
}));

it.each([
  {
    page: "bookmarks",
    Component: BookmarksPage,
    backLabel: "Back to Hub",
    backPath: "/cohort/sample/hub",
  },
  {
    page: "notes",
    Component: NotesPage,
    backLabel: "Back to Curriculum",
    backPath: "/cohort/sample/curriculum",
  },
])("shows a retry button and back link when $page fail to load", async ({
  page,
  Component,
  backLabel,
  backPath,
}) => {
  render(
    <MemoryRouter initialEntries={[`/cohort/sample/${page}`]}>
      <Routes>
        <Route path={`/cohort/:slug/${page}`} element={<Component />} />
      </Routes>
    </MemoryRouter>,
  );

  expect(await screen.findByText(`Could not load ${page}`)).toBeVisible();
  expect(screen.getByRole("button", { name: "Try again" })).toBeEnabled();
  expect(screen.getByRole("link", { name: backLabel })).toHaveAttribute("href", backPath);
});
