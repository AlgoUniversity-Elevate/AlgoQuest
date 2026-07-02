import { test, expect } from "@playwright/test";

test.describe("Dashboard", () => {
  test("loads and shows enrolled cohort card", async ({ page }) => {
    await page.goto("/dashboard");
    await expect(page).toHaveURL("/dashboard");
    // Wait for skeletons to resolve — cohort cards load async from API
    await expect(page.getByText("Your Courses")).toBeVisible({ timeout: 10000 });
    await expect(page.getByText(/System Design Cohort/i).first()).toBeVisible({ timeout: 15000 });
  });

  test("unauthenticated access redirects to signin", async ({ page }) => {
    // Navigate to home first so localStorage is accessible
    await page.goto("/");
    await page.evaluate(() => localStorage.removeItem("auth_token"));
    await page.goto("/dashboard");
    await expect(page).toHaveURL(/signin/, { timeout: 10000 });
  });

  test("profile page is reachable via direct nav", async ({ page }) => {
    await page.goto("/profile");
    // Profile page should load (not redirect to signin since we're authenticated)
    await expect(page).not.toHaveURL(/signin/);
    await expect(page).toHaveURL("/profile", { timeout: 8000 });
  });
});
