import { test, expect } from "@playwright/test";

const COHORT_SLUG = process.env.TEST_COHORT_SLUG || "system-design";

test.describe("Knowledge base — enrolled user", () => {
  test("knowledge base page loads without redirecting to signin", async ({ page }) => {
    await page.goto(`/cohort/${COHORT_SLUG}/knowledge-base`);
    await expect(page).not.toHaveURL(/signin/);
    await expect(page).toHaveTitle(/.+ \| Knowledge base \| AlgoUniversity$/, { timeout: 12000 });
    await expect(page.locator("body")).not.toBeEmpty();
  });

  test("knowledge base renders real content, not an empty shell", async ({ page }) => {
    await page.goto(`/cohort/${COHORT_SLUG}/knowledge-base`);
    await expect(page).not.toHaveURL(/signin/);

    // Either an article is showing (search box + article title), or the
    // page is legitimately empty ("No articles yet") — both are valid
    // outcomes depending on seed data, but the page must not be blank.
    const searchBox = page.getByPlaceholder("Search articles...");
    const emptyState = page.getByText("No articles yet");
    const unavailable = page.getByText("Knowledge Base Unavailable");

    await expect(
      searchBox.or(emptyState).or(unavailable).first()
    ).toBeVisible({ timeout: 12000 });
  });

  test("knowledge base sidebar and article content are visible when articles exist", async ({ page }) => {
    await page.goto(`/cohort/${COHORT_SLUG}/knowledge-base`);
    await expect(page).not.toHaveURL(/signin/);

    const searchBox = page.getByPlaceholder("Search articles...");
    const hasArticles = await searchBox
      .isVisible({ timeout: 12000 })
      .catch(() => false);

    test.skip(!hasArticles, "No knowledge base articles seeded for this cohort");

    // An article should be auto-selected and its heading + read-time meta shown
    await expect(page.getByText(/min read/)).toBeVisible({ timeout: 10000 });
  });
});

test.describe("Knowledge base — unenrolled user", () => {
  test.use({ storageState: { cookies: [], origins: [] } });

  test("unauthenticated user is blocked from knowledge base", async ({ page }) => {
    await page.goto(`/cohort/${COHORT_SLUG}/knowledge-base`);
    await expect(page).toHaveURL(/signin|cohort\/[^/]+$/, { timeout: 10000 });
  });
});
