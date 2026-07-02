import { test, expect } from "@playwright/test";

const API_BASE = process.env.API_BASE_URL || "http://localhost:8000";

test.describe("Payment flow (API)", () => {
  test("create order endpoint requires auth — returns 4xx", async ({ request }) => {
    const res = await request.post(`${API_BASE}/api/order`, {
      data: { cohort_slug: process.env.TEST_COHORT_SLUG },
    });
    // Without a token, backend returns 400 or 401
    expect([400, 401]).toContain(res.status());
  });

  test("create order returns response for enrolled user", async ({ page, request }) => {
    await page.goto("/dashboard");
    const token = await page.evaluate(() => localStorage.getItem("auth_token"));

    const res = await request.post(`${API_BASE}/api/order`, {
      headers: { Authorization: `Bearer ${token}` },
      data: { cohort_slug: process.env.TEST_COHORT_SLUG },
    });
    // 200/201 (new order) or 400 (already enrolled) — not a 5xx
    expect(res.status()).toBeLessThan(500);
  });

  test("payment verify endpoint rejects tampered payload", async ({ request }) => {
    const res = await request.post(`${API_BASE}/api/payment/verify`, {
      data: {
        razorpay_order_id: "fake_order",
        razorpay_payment_id: "fake_payment",
        razorpay_signature: "tampered_signature",
      },
    });
    expect([400, 401, 403]).toContain(res.status());
  });
});
