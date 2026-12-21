import { test, expect } from "@playwright/test";

const COHORT_SLUG = process.env.TEST_COHORT_SLUG || "system-design";
const API_BASE = process.env.API_BASE_URL || "http://localhost:8000";

// Helper: get auth token from browser localStorage
async function getToken(page: import("@playwright/test").Page) {
  await page.goto("/dashboard");
  return page.evaluate(() => localStorage.getItem("auth_token"));
}

// Helper: get curriculum and return the first published lesson found
async function getFirstLesson(
  request: import("@playwright/test").APIRequestContext,
  token: string
) {
  const res = await request.get(`${API_BASE}/api/curriculum/${COHORT_SLUG}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  const data = await res.json();
  return data?.modules?.flatMap((m: { lessons: { id: number }[] }) => m.lessons)?.[0] ?? null;
}

test.describe("Lesson notes diary", () => {
  test("note created via API appears on the notes diary page", async ({ page, request }) => {
    const token = await getToken(page);
    const lesson = await getFirstLesson(request, token!);
    expect(lesson, "No lesson found — run: python manage.py create_test_user").toBeTruthy();

    const noteContent = `e2e note ${Date.now()}`;

    const createRes = await request.post(
      `${API_BASE}/api/curriculum/${COHORT_SLUG}/lesson/${lesson.id}/notes`,
      {
        headers: { Authorization: `Bearer ${token}` },
        data: { content: noteContent, timestamp: 12 },
      }
    );
    expect(createRes.ok(), `Create note returned ${createRes.status()}`).toBeTruthy();
    const { note } = await createRes.json();
    expect(note?.id).toBeTruthy();

    await page.goto(`/cohort/${COHORT_SLUG}/notes`);
    await expect(page).not.toHaveURL(/signin/);
    await expect(page.getByText(noteContent)).toBeVisible({ timeout: 15000 });

    // Clean up so repeated runs don't pile up notes
    await request.delete(
      `${API_BASE}/api/curriculum/${COHORT_SLUG}/lesson/${lesson.id}/notes/${note.id}`,
      { headers: { Authorization: `Bearer ${token}` } }
    );
  });

  test("notes diary page loads without redirecting to signin", async ({ page }) => {
    await page.goto(`/cohort/${COHORT_SLUG}/notes`);
    await expect(page).not.toHaveURL(/signin/);
    await expect(page).toHaveTitle(/.+ \| Notes \| AlgoUniversity$/, { timeout: 15000 });
    await expect(page.locator("body")).not.toBeEmpty();
  });
});

test.describe("Lecture thread discussion", () => {
  test("discussion post created via API appears in the lecture thread", async ({ page, request }) => {
    const token = await getToken(page);
    const lesson = await getFirstLesson(request, token!);
    expect(lesson, "No lesson found — run: python manage.py create_test_user").toBeTruthy();

    const postContent = `e2e discussion post ${Date.now()}`;

    const createRes = await request.post(
      `${API_BASE}/api/curriculum/${COHORT_SLUG}/lesson/${lesson.id}/discussion`,
      {
        headers: { Authorization: `Bearer ${token}` },
        data: { content: postContent },
      }
    );
    expect(createRes.ok(), `Create post returned ${createRes.status()}`).toBeTruthy();
    const { post } = await createRes.json();
    expect(post?.id).toBeTruthy();

    await page.goto(`/cohort/${COHORT_SLUG}/curriculum?lesson=${lesson.id}`);
    await expect(page).not.toHaveURL(/signin/);
    await expect(page.getByText("Lecture Thread")).toBeVisible({ timeout: 15000 });
    await expect(page.getByText(postContent)).toBeVisible({ timeout: 15000 });

    // Clean up so repeated runs don't pile up posts
    await request.delete(
      `${API_BASE}/api/curriculum/${COHORT_SLUG}/lesson/${lesson.id}/discussion/${post.id}`,
      { headers: { Authorization: `Bearer ${token}` } }
    );
  });
});
