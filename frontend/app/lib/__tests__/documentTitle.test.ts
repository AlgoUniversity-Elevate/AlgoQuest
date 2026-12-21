// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { beforeEach, describe, expect, it } from "vitest";
import {
  getCohortPageTitleFallback,
  setCohortPageDocumentTitle,
  type CohortPageName,
} from "~/lib/documentTitle";

describe("cohort page document titles", () => {
  beforeEach(() => {
    document.title = "";
  });

  it.each([
    ["Notes", "Notes | AlgoUniversity"],
    ["Saved lessons", "Saved lessons | AlgoUniversity"],
    ["Leaderboard", "Leaderboard | AlgoUniversity"],
    ["Knowledge base", "Knowledge base | AlgoUniversity"],
    ["Course hub", "Course hub | AlgoUniversity"],
    ["Course", "Course | AlgoUniversity"],
  ] satisfies [CohortPageName, string][])(
    "uses the fallback title for %s",
    (pageName, expected) => {
      expect(getCohortPageTitleFallback(pageName)).toBe(expected);
    },
  );

  it.each([
    ["Notes", "Foundation Cohort | Notes | AlgoUniversity"],
    ["Saved lessons", "Foundation Cohort | Saved lessons | AlgoUniversity"],
    ["Leaderboard", "Foundation Cohort | Leaderboard | AlgoUniversity"],
    ["Knowledge base", "Foundation Cohort | Knowledge base | AlgoUniversity"],
    ["Course hub", "Foundation Cohort | Course hub | AlgoUniversity"],
    ["Course", "Foundation Cohort | Course | AlgoUniversity"],
  ] satisfies [CohortPageName, string][])(
    "sets the dynamic document title for %s",
    (pageName, expected) => {
      setCohortPageDocumentTitle("Foundation Cohort", pageName);
      expect(document.title).toBe(expected);
    },
  );

  it("does not replace the fallback title while the cohort name is empty", () => {
    document.title = "Notes | AlgoUniversity";
    setCohortPageDocumentTitle("", "Notes");
    expect(document.title).toBe("Notes | AlgoUniversity");
  });
});
