// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0

export type CohortPageName =
  | "Notes"
  | "Saved lessons"
  | "Leaderboard"
  | "Knowledge base"
  | "Course hub"
  | "Course";

export function getCohortPageTitleFallback(pageName: CohortPageName): string {
  return `${pageName} | AlgoUniversity`;
}

export function setCohortPageDocumentTitle(
  cohortName: string,
  pageName: CohortPageName,
): void {
  if (cohortName) {
    document.title = `${cohortName} | ${pageName} | AlgoUniversity`;
  }
}
