// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const COHORT_SLUG = process.env.TEST_COHORT_SLUG || "system-design";

async function expectZeroCriticalAxeViolations(page: Page) {
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .exclude("iframe")
    .analyze();

  const critical = results.violations.filter((v) => v.impact === "critical");
  expect(
    critical,
    `Critical axe violations:\n${JSON.stringify(critical, null, 2)}`
  ).toEqual([]);
}

test.describe("WCAG 2.1 AA axe-core audits (public)", () => {
  test.use({ storageState: { cookies: [], origins: [] } });

  test("landing page has zero critical axe violations and supports skip-link", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator("main#main-content")).toBeVisible({ timeout: 10000 });

    await page.keyboard.press("Tab");
    const skipLink = page.getByRole("link", { name: "Skip to main content" });
    await expect(skipLink).toBeFocused();

    await expectZeroCriticalAxeViolations(page);
  });

  test("full keyboard path through checkout plan selection and enroll modal", async ({ page }) => {
    await page.goto(`/cohort/${COHORT_SLUG}`);

    const selectPlanBtn = page.getByRole("button", { name: /Select .* plan/i }).first();
    await expect(selectPlanBtn).toBeVisible({ timeout: 12000 });
    await selectPlanBtn.focus();
    await page.keyboard.press("Enter");
    await expect(selectPlanBtn).toHaveAttribute("aria-pressed", "true");

    const enrollBtn = page.getByRole("button", { name: /Enroll Now|Start Trial/i }).first();
    await enrollBtn.focus();
    await page.keyboard.press("Enter");

    const enrollDialog = page.getByRole("dialog", { name: "Confirm Enrollment" });
    await expect(enrollDialog).toBeVisible({ timeout: 5000 });
    await expect(enrollDialog).toHaveAttribute("aria-modal", "true");

    // Verify Tab stays trapped inside the enrollment dialog
    for (let i = 0; i < 6; i++) {
      await page.keyboard.press("Tab");
      const inside = await enrollDialog.evaluate((el) => el.contains(document.activeElement));
      expect(inside).toBe(true);
    }

    // Escape closes the modal and returns focus to the trigger button
    await page.keyboard.press("Escape");
    await expect(enrollDialog).toBeHidden();
    await expect(enrollBtn).toBeFocused();
  });
});

test.describe("WCAG 2.1 AA axe-core audits (authenticated)", () => {
  test("dashboard has zero critical axe violations in dark and light mode", async ({ page }) => {
    await page.goto("/dashboard");
    await expect(page.getByText("My Courses")).toBeVisible({ timeout: 12000 });
    await expectZeroCriticalAxeViolations(page);

    await page.getByRole("button", { name: /toggle color mode/i }).click();
    await expect(page.locator("html")).toHaveAttribute("data-color-mode", "light");
    await expectZeroCriticalAxeViolations(page);
  });

  test("lesson page has zero critical axe violations and supports keyboard path", async ({ page }) => {
    await page.goto(`/cohort/${COHORT_SLUG}/curriculum`);
    const courseNav = page.getByRole("navigation", { name: "Course content" });
    await expect(courseNav).toBeVisible({ timeout: 15000 });

    await expectZeroCriticalAxeViolations(page);

    // Keyboard path through sidebar lessons
    const firstLessonBtn = courseNav.locator("ul button[aria-current], ul li div button").first();
    await expect(firstLessonBtn).toBeVisible({ timeout: 10000 });
    await firstLessonBtn.focus();
    await expect(firstLessonBtn).toBeFocused();
    await page.keyboard.press("Enter");

    // Global search dialog focus trap & return
    const searchTrigger = page.getByRole("button", { name: /Search \(Cmd\+K\)/i });
    await searchTrigger.focus();
    await page.keyboard.press("Enter");
    const searchDialog = page.getByRole("dialog", { name: "Search course content" });
    await expect(searchDialog).toBeVisible();
    await expect(searchDialog).toHaveAttribute("aria-modal", "true");

    for (let i = 0; i < 4; i++) {
      await page.keyboard.press("Tab");
      const inside = await searchDialog.evaluate((el) => el.contains(document.activeElement));
      expect(inside).toBe(true);
    }

    await page.keyboard.press("Escape");
    await expect(searchDialog).toBeHidden();
    await expect(searchTrigger).toBeFocused();
  });

  test("profile page has zero critical axe violations in dark and light mode", async ({ page }) => {
    await page.goto("/profile");
    await expect(page.getByRole("heading", { name: "Your Profile" })).toBeVisible({ timeout: 15000 });
    await expectZeroCriticalAxeViolations(page);

    await page.getByRole("button", { name: /toggle color mode/i }).click();
    await expect(page.locator("html")).toHaveAttribute("data-color-mode", "light");
    await expectZeroCriticalAxeViolations(page);
  });
});
