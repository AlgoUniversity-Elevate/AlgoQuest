import { test as setup, expect } from "@playwright/test";
import path from "path";

const authFile = path.join(__dirname, "auth-state.json");

setup("authenticate as enrolled user", async ({ page }) => {
  const email = process.env.TEST_USER_EMAIL;
  const password = process.env.TEST_USER_PASSWORD;

  if (!email || !password) {
    throw new Error(
      "TEST_USER_EMAIL and TEST_USER_PASSWORD must be set. " +
      "Create a test user in Django: manage.py shell → User.objects.create_user(...)"
    );
  }

  await page.goto("/signin");
  await page.getByPlaceholder("you@example.com").fill(email);
  await page.getByPlaceholder("Enter your password").fill(password);
  await page.getByRole("button", { name: /sign in/i }).click();

  const landed = await page.waitForURL("/dashboard", { timeout: 15000 }).then(() => true).catch(() => false);

  if (!landed) {
    const currentUrl = page.url();
    throw new Error(
      `Login failed — still on ${currentUrl}.\n` +
      `Make sure the user "${email}" exists in the Django DB and is active.\n` +
      `Run: cd backend && python manage.py create_test_user`
    );
  }

  await page.context().storageState({ path: authFile });
  console.log(`✓ Auth state saved to ${authFile}`);
});
