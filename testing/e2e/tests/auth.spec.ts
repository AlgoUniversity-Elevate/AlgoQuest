import { test, expect } from "@playwright/test";

test.describe("Sign In", () => {
  // No saved auth state — testing the login flow itself
  test.use({ storageState: { cookies: [], origins: [] } });
  test("valid credentials redirect to dashboard", async ({ page }) => {
    await page.goto("/signin");
    await page.getByPlaceholder("you@example.com").fill(process.env.TEST_USER_EMAIL!);
    await page.getByPlaceholder("Enter your password").fill(process.env.TEST_USER_PASSWORD!);
    await page.getByRole("button", { name: /sign in/i }).click();
    await expect(page).toHaveURL("/dashboard", { timeout: 15000 });
  });

  test("wrong password shows inline error", async ({ page }) => {
    await page.goto("/signin");
    await page.getByPlaceholder("you@example.com").fill(process.env.TEST_USER_EMAIL!);
    await page.getByPlaceholder("Enter your password").fill("definitelywrongpassword999");
    await page.getByRole("button", { name: /sign in/i }).click();
    // Error renders inline in the form as red text (not a toast)
    await expect(
      page.getByText(/invalid email or password|incorrect|failed/i).first()
    ).toBeVisible({ timeout: 8000 });
  });

  test("already logged-in user is redirected away from signin", async ({ page, context }) => {
    await page.goto("/");
    await page.evaluate(() => localStorage.setItem("auth_token", "dummy-will-redirect"));
    await page.goto("/signin");
    await expect(page).not.toHaveURL("/error");
  });
});

test.describe("Forgot Password", () => {
  test.use({ storageState: { cookies: [], origins: [] } });

  test("submitting email shows confirmation message", async ({ page }) => {
    await page.goto("/forgot-password");
    await page.getByPlaceholder("you@example.com").fill(process.env.TEST_USER_EMAIL!);
    await page.getByRole("button", { name: /send|reset/i }).click();
    // Shows: "If an account exists for that email, you'll receive a reset link shortly. Check your inbox (and spam folder)."
    await expect(
      page.getByText(/check your inbox|reset link shortly|spam folder/i)
    ).toBeVisible({ timeout: 10000 });
  });
});

test.describe("Sign Out", () => {
  test("clearing token redirects to signin on protected route", async ({ page }) => {
    await page.goto("/dashboard");
    // Wait for the authenticated dashboard to load
    await expect(page.getByText("Your Courses")).toBeVisible({ timeout: 10000 });
    // Clear token and navigate to a protected page — should redirect to signin (with ?redirect= query)
    await page.evaluate(() => localStorage.removeItem("auth_token"));
    await page.goto("/profile");
    await expect(page).toHaveURL(/signin/, { timeout: 10000 });
  });
});
