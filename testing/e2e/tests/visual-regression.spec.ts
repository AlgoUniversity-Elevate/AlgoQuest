/// <reference types="node" />
import { test, expect } from "@playwright/test";

const viewports = [
  { name: "mobile", width: 375, height: 812 },
  { name: "tablet", width: 768, height: 1024 },
  { name: "desktop", width: 1440, height: 900 },
];

const themes = ["light", "dark"] as const;

test.setTimeout(90000);

test.beforeEach(async ({ page }) => {
  await page.clock.setFixedTime(
    new Date("2026-12-19T12:00:00Z")
  );
});

test.describe("Landing page visual regression", () => {

  test.use({
    storageState: { cookies: [], origins: [] },
  });

  for (const viewport of viewports) {
    for (const theme of themes) {
      test(`landing-${viewport.name}-${theme}`, async ({ page }) => {
        await page.setViewportSize({
          width: viewport.width,
          height: viewport.height,
        });

       
        await page.emulateMedia({ reducedMotion: "reduce" });
        await page.goto("/");
        const themeButton = page.getByRole("button", {
  name: `Switch to ${theme} theme`,
  exact: true,
});

if (await themeButton.isVisible()) {
  await themeButton.click();
}
        await expect(page.locator("html")).toHaveAttribute(
          "data-color-mode",
          theme,
          { timeout: 10000 }
   );
        await expect(page).toHaveTitle(
          /AlgoUniversity|AlgoElevate|AlgoQuest/i
        );

        await page.evaluate(() => document.fonts.ready);
        await page.evaluate(async () => {
  for (
    let y = 0;
    y < document.documentElement.scrollHeight;
    y += window.innerHeight / 2
  ) {
    window.scrollTo(0, y);
    await new Promise((resolve) => setTimeout(resolve, 300));
  }

  window.scrollTo(0, 0);
});

await page.waitForTimeout(1000);

// Temporary visual regression verification
if (viewport.name === "mobile" && theme === "light") {
  await page.addStyleTag({
    content: "body { filter: invert(1) !important; }",
  });
}

        await expect(page).toHaveScreenshot(
          `landing-${viewport.name}-${theme}.png`,
          {
            fullPage: true,
            animations: "disabled",
          }
        );
      });
    }
  }
});
test.describe("Dashboard visual regression", () => {
  test.setTimeout(90000);

  for (const viewport of viewports) {
    for (const theme of themes) {
      test(`dashboard-${viewport.name}-${theme}`, async ({ page }) => {
        await page.setViewportSize({
          width: viewport.width,
          height: viewport.height,
        });

        await page.emulateMedia({
          reducedMotion: "reduce",
        });
await page.addInitScript(() => {
  localStorage.removeItem("algoquest_recent_lessons_v1");
});

await page.route("**/api/progress/recent-lessons", async (route) => {
  await route.fulfill({
    status: 200,
    contentType: "application/json",
    body: JSON.stringify([]),
  });
});
    await page.goto("/dashboard");

await expect(page.getByText("My Courses"))
  .toBeVisible({ timeout: 15000 });

await expect(
  page.getByRole("heading", { name: "My Courses", exact: true })
    .locator("../..")
    .getByText("System Design Cohort", { exact: true })
).toBeVisible({ timeout: 60000 });

const currentMode = await page.locator("html")
  .getAttribute("data-color-mode");

if (currentMode !== theme) {
  await page.getByRole("button", {
    name: "Toggle color mode",
    exact: true,
  }).click();
}

await expect(page.locator("html")).toHaveAttribute(
  "data-color-mode",
  theme,
  { timeout: 10000 }
);

        await page.evaluate(() => document.fonts.ready);

        await page.waitForTimeout(1000);

        await expect(page).toHaveScreenshot(
          `dashboard-${viewport.name}-${theme}.png`,
          {
            fullPage: true,
            animations: "disabled",
          }
        );
      });
    }
  }
});
test.describe("Cohort visual regression", () => {
  test.setTimeout(90000);

  const COHORT_SLUG =
    process.env.TEST_COHORT_SLUG || "system-design";

  for (const viewport of viewports) {
    for (const theme of themes) {
      test(`cohort-${viewport.name}-${theme}`, async ({ page }) => {
        await page.setViewportSize({
          width: viewport.width,
          height: viewport.height,
        });

        await page.emulateMedia({
          reducedMotion: "reduce",
        });
        await page.addInitScript(() => {
          Math.random = () => 0.5;
        });

        await page.goto(`/cohort/${COHORT_SLUG}`, {
          waitUntil: "domcontentloaded",
        });
        await expect(page).not.toHaveURL(/signin/);

        await expect(
          page.getByText("Enrolled", { exact: true }).first()
        ).toBeVisible({ timeout: 60000 });

        const currentMode = await page.locator("html")
          .getAttribute("data-color-mode");

        if (currentMode !== theme) {
          await page.getByRole("button", {
            name: "Toggle color mode",
            exact: true,
          }).click();
        }

        await expect(page.locator("html")).toHaveAttribute(
          "data-color-mode",
          theme,
          { timeout: 10000 }
        );

        await page.evaluate(() => document.fonts.ready);

        await page.waitForTimeout(1000);

         await page.addStyleTag({
           content: `
            div.fixed.bottom-28.left-4.z-40 {
             visibility: hidden !important;
            }
        `,
      });

         await expect(page).toHaveScreenshot(
        `cohort-${viewport.name}-${theme}.png`,
       {
         fullPage: true,
         animations: "disabled",
        }
    );
      });
    }
  }
});
test.describe("Lesson visual regression", () => {
  test.setTimeout(90000);

  const COHORT_SLUG =
    process.env.TEST_COHORT_SLUG || "system-design";

  const API_BASE =
    process.env.API_BASE_URL || "http://localhost:8000";

  for (const viewport of viewports) {
    for (const theme of themes) {
      test(`lesson-${viewport.name}-${theme}`, async ({
        page,
        request,
      }) => {
        await page.setViewportSize({
          width: viewport.width,
          height: viewport.height,
        });

        await page.emulateMedia({
          reducedMotion: "reduce",
        });

        await page.goto("/dashboard", {
          waitUntil: "domcontentloaded",
        });

        await expect(
          page.getByRole("heading", {
          name: "My Courses",
          exact: true,
          })
        ).toBeVisible({ timeout: 60000 });

        const token = await page.evaluate(() =>
          localStorage.getItem("auth_token")
        );

        expect(token).toBeTruthy();

        const response = await request.get(
          `${API_BASE}/api/curriculum/${COHORT_SLUG}`,
          {
            headers: {
              Authorization: `Bearer ${token}`,
            },
          }
        );

        expect(response.ok()).toBeTruthy();

        const data = await response.json();

        const lesson = data.modules
          ?.flatMap(
            (m: {
              lessons: { id: number; title: string }[];
            }) => m.lessons
          )?.[0];

        expect(lesson, "No test lesson found").toBeTruthy();

        await page.goto(
          `/cohort/${COHORT_SLUG}/curriculum?lesson=${lesson.id}`,
          { waitUntil: "domcontentloaded" }
        );

        await expect(page).not.toHaveURL(/signin/);

        await expect(
          page.getByRole("heading", {
            name: lesson.title,
            exact: true,
            level: 1,
          })
        ).toBeVisible({ timeout: 60000 });

        const currentMode = await page
          .locator("html")
          .getAttribute("data-color-mode");

        if (currentMode !== theme) {
          await page
            .getByRole("button", {
              name: "Toggle color mode",
              exact: true,
            })
            .click();
        }

        await expect(page.locator("html")).toHaveAttribute(
          "data-color-mode",
          theme,
          { timeout: 10000 }
        );

        await page.evaluate(() => document.fonts.ready);

        await page.waitForTimeout(1000);

        await expect(page).toHaveScreenshot(
          `lesson-${viewport.name}-${theme}.png`,
          {
            fullPage: true,
            animations: "disabled",
          }
        );
      });
    }
  }
});
test.describe("Profile visual regression", () => {
  test.setTimeout(90000);

  for (const viewport of viewports) {
    for (const theme of themes) {
      test(`profile-${viewport.name}-${theme}`, async ({ page }) => {
    
        await page.setViewportSize({
          width: viewport.width,
          height: viewport.height,
        });

        await page.emulateMedia({
          reducedMotion: "reduce",
        });

        await page.goto("/dashboard", {
          waitUntil: "domcontentloaded",
        });

        await expect(
          page.getByText("My Courses")
        ).toBeVisible({ timeout: 60000 });

        await page.getByRole("button", {
          name: /User menu for/i,
        }).click({ timeout: 30000 });

        await page.getByRole("menuitem", {
          name: "Profile",
          exact: true,
        }).click();

        await expect(page).toHaveURL(/\/profile$/);

        await expect(page).not.toHaveURL(/signin/);

        await expect(
          page.getByRole("heading", {
            name: "Your Profile",
            exact: true,
          })
        ).toBeVisible({ timeout: 60000 });

        await expect(
          page.getByRole("button", {
            name: "Edit Profile",
            exact: true,
          })
        ).toBeVisible({ timeout: 60000 });

        const currentMode = await page
          .locator("html")
          .getAttribute("data-color-mode");

        if (currentMode !== theme) {
          await page
            .getByRole("button", {
              name: "Toggle color mode",
              exact: true,
            })
            .click();
        }

        await expect(page.locator("html")).toHaveAttribute(
          "data-color-mode",
          theme,
          { timeout: 10000 }
        );

        await page.evaluate(() => document.fonts.ready);

        await page.waitForTimeout(1000);

        await expect(page).toHaveScreenshot(
          `profile-${viewport.name}-${theme}.png`,
          {
            fullPage: true,
            animations: "disabled",
          }
        );
      });
    }
  }
});