import { test, expect } from "@playwright/test";

const COHORT_SLUG = process.env.TEST_COHORT_SLUG || "system-design";
const API_BASE = process.env.API_BASE_URL || "http://localhost:8000";

async function getToken(page: import("@playwright/test").Page) {
  await page.goto("/dashboard");
  return page.evaluate(() => localStorage.getItem("auth_token"));
}

async function getLessonByType(
  request: import("@playwright/test").APIRequestContext,
  token: string,
  type: string
) {
  const res = await request.get(`${API_BASE}/api/curriculum/${COHORT_SLUG}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  const data = await res.json();
  return data?.modules
    ?.flatMap((m: { lessons: { lessonType: string; id: number; title: string }[] }) => m.lessons)
    ?.find((l: { lessonType: string }) => l.lessonType === type) ?? null;
}

async function toggleBookmark(
  request: import("@playwright/test").APIRequestContext,
  token: string,
  lessonId: number
) {
  const res = await request.post(
    `${API_BASE}/api/progress/lesson/${lessonId}/bookmark`,
    { headers: { Authorization: `Bearer ${token}` } }
  );
  const data = await res.json();
  return data.isBookmarked as boolean;
}

test.describe("Lesson bookmarks", () => {
  // Both tests toggle the same seeded lesson's bookmark — run in order so
  // they don't race each other's state.
  test.describe.configure({ mode: "serial" });

  test("bookmarking a lesson shows it on the bookmarks page", async ({ page, request }) => {
    const token = await getToken(page);
    const lesson = await getLessonByType(request, token!, "video");
    expect(lesson, "No video lesson — run: python manage.py create_test_user").toBeTruthy();

    let isBookmarked = await toggleBookmark(request, token!, lesson.id);
    if (!isBookmarked) {
      isBookmarked = await toggleBookmark(request, token!, lesson.id);
    }
    expect(isBookmarked).toBe(true);

    await page.goto(`/cohort/${COHORT_SLUG}/bookmarks`);
    await expect(page).not.toHaveURL(/signin/);
    await expect(page).toHaveTitle(/.+ \| Saved lessons \| AlgoUniversity$/, { timeout: 12000 });
    await expect(page.getByText(lesson.title).first()).toBeVisible({ timeout: 12000 });

    // cleanup
    await toggleBookmark(request, token!, lesson.id);
  });

  test("un-bookmarking a lesson removes it from the bookmarks page", async ({ page, request }) => {
    const token = await getToken(page);
    const lesson = await getLessonByType(request, token!, "video");
    expect(lesson, "No video lesson — run: python manage.py create_test_user").toBeTruthy();

    let isBookmarked = await toggleBookmark(request, token!, lesson.id);
    if (!isBookmarked) {
      isBookmarked = await toggleBookmark(request, token!, lesson.id);
    }
    expect(isBookmarked).toBe(true);

    isBookmarked = await toggleBookmark(request, token!, lesson.id);
    expect(isBookmarked).toBe(false);

    await page.goto(`/cohort/${COHORT_SLUG}/bookmarks`);
    await expect(page).not.toHaveURL(/signin/);
    await expect(page.getByText(lesson.title).first()).not.toBeVisible({ timeout: 8000 });
  });
});
