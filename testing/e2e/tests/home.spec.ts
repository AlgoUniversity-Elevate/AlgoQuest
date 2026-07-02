import { test, expect } from "@playwright/test";

// Home page tests don't need auth
test.use({ storageState: { cookies: [], origins: [] } });

test.describe("Home / Landing page", () => {
  test("loads without errors", async ({ page }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(err.message));
    await page.goto("/");
    await expect(page).toHaveTitle(/AlgoUniversity|AlgoElevate/i);
    expect(errors).toHaveLength(0);
  });

  test("CTA button is visible and clickable", async ({ page }) => {
    await page.goto("/");
    // CTA text is dynamic from DB (e.g. "Explore Cohorts - Limited Seats")
    const cta = page.getByRole("link", { name: /explore|cohort|enroll|join|get started|apply/i }).first();
    await expect(cta).toBeVisible({ timeout: 8000 });
  });

  test("signin link navigates to signin page", async ({ page }) => {
    await page.goto("/");
    await page.getByRole("link", { name: /sign in|login/i }).first().click();
    await expect(page).toHaveURL(/signin/);
  });

  test("FAQ page loads", async ({ page }) => {
    await page.goto("/faq");
    await expect(page).toHaveTitle(/FAQ|AlgoUniversity/i);
    await expect(page.locator("h1, h2").first()).toBeVisible();
  });

  test("showcase page loads", async ({ page }) => {
    await page.goto("/showcase");
    await expect(page).not.toHaveURL(/error/);
    await expect(page.locator("body")).not.toBeEmpty();
  });
});
