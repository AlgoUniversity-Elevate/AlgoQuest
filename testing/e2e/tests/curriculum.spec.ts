import { test, expect } from "@playwright/test";

const COHORT_SLUG = process.env.TEST_COHORT_SLUG || "system-design";

test.describe("Curriculum — enrolled user", () => {
  test("cohort page shows enrolled status", async ({ page }) => {
    await page.goto(`/cohort/${COHORT_SLUG}`);
    await expect(page).not.toHaveURL(/signin/);
    // Green "Enrolled" badge is visible in the hero section
    await expect(
      page.getByText("Enrolled", { exact: true }).first()
    ).toBeVisible({ timeout: 12000 });
  });

  test("curriculum page loads without redirecting to signin", async ({ page }) => {
    await page.goto(`/cohort/${COHORT_SLUG}/curriculum`);
    // Should stay in the cohort area (either curriculum or cohort landing — both are valid if no lessons published)
    await expect(page).not.toHaveURL(/signin/);
    await expect(page).toHaveTitle(/.+ \| Course \| AlgoUniversity$/, { timeout: 12000 });
    await expect(page.locator("body")).not.toBeEmpty();
  });

  test("cohort hub page is accessible", async ({ page }) => {
    await page.goto(`/cohort/${COHORT_SLUG}/hub`);
    await expect(page).not.toHaveURL(/signin/);
    await expect(page).toHaveTitle(/.+ \| Course hub \| AlgoUniversity$/, { timeout: 12000 });
    await expect(page.locator("body")).not.toBeEmpty();
  });
});

test.describe("Curriculum — unenrolled user", () => {
  test.use({ storageState: { cookies: [], origins: [] } });

  test("unauthenticated user is blocked from curriculum", async ({ page }) => {
    await page.goto(`/cohort/${COHORT_SLUG}/curriculum`);
    // Should land on signin or cohort landing, not inside curriculum
    await expect(page).toHaveURL(/signin|cohort\/[^/]+$/, { timeout: 10000 });
  });
});
