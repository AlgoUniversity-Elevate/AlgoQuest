// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
/**
 * Local proof spec for the paid checkout flow (issue #226).
 *
 * Skipped unless E2E_PAYMENTS=1. To run it locally:
 *   1. Start the stub Razorpay Orders API (this spec starts it on port 8123).
 *   2. Start the backend with:
 *        RAZORPAY_KEY_ID=rzp_test_local
 *        RAZORPAY_KEY_SECRET=local-test-secret
 *        RAZORPAY_BASE_URL=http://127.0.0.1:8123/v1
 *   3. Seed the three paid cohorts (issue226-paid-e2e, issue226-paid-e2e-error,
 *      issue226-paid-e2e-api) for the e2e user.
 *   4. Set TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL, API_URL and E2E_PAYMENTS=1.
 */
import { test, expect } from "@playwright/test";
import * as crypto from "crypto";
import * as fs from "fs";
import * as http from "http";
import * as path from "path";

const PAYMENTS_E2E = process.env.E2E_PAYMENTS === "1";
const BACKEND_URL = process.env.API_URL || "http://localhost:8000";
const BASE_URL = process.env.BASE_URL || "http://localhost:3000";
const RAZORPAY_SECRET = process.env.RAZORPAY_KEY_SECRET || "local-test-secret";
const STUB_PORT = Number(process.env.RAZORPAY_STUB_PORT || "8123");

const COHORT_SUCCESS = "issue226-paid-e2e";
const COHORT_ERROR = "issue226-paid-e2e-error";
const COHORT_API = "issue226-paid-e2e-api";

let stubServer: http.Server | undefined;
let stubOrderCounter = 0;

function sign(message: string): string {
  return crypto.createHmac("sha256", RAZORPAY_SECRET).update(message).digest("hex");
}

function getAuthToken(): string {
  const statePath = path.join(__dirname, "..", "fixtures", "auth-state.json");
  const state = JSON.parse(fs.readFileSync(statePath, "utf-8"));
  for (const origin of state.origins || []) {
    for (const item of origin.localStorage || []) {
      if (item.name === "auth_token") {
        return item.value;
      }
    }
  }
  throw new Error(`No auth_token found in ${statePath}`);
}

function authHeaders(): Record<string, string> {
  return {
    "Content-Type": "application/json",
    Authorization: `Bearer ${getAuthToken()}`,
  };
}

async function saveProofShot(page: import("@playwright/test").Page, name: string) {
  const dir = process.env.PROOF_SCREENSHOTS_DIR;
  if (!dir) return;
  await page.screenshot({ path: path.join(dir, name), fullPage: true });
}

function stubCheckoutScript(paymentId: string, badSignature: boolean): string {
  return `
window.Razorpay = function (options) {
  this.open = async function () {
    var paymentId = ${JSON.stringify(paymentId)};
    var signature = "invalid-e2e-signature";
    ${badSignature ? "" : `
    var enc = new TextEncoder();
    var key = await crypto.subtle.importKey(
      "raw",
      enc.encode(${JSON.stringify(RAZORPAY_SECRET)}),
      { name: "HMAC", hash: "SHA-256" },
      false,
      ["sign"]
    );
    var buf = await crypto.subtle.sign("HMAC", key, enc.encode(options.order_id + "|" + paymentId));
    signature = Array.from(new Uint8Array(buf)).map(function (b) {
      return b.toString(16).padStart(2, "0");
    }).join("");
    `}
    options.handler({
      razorpay_payment_id: paymentId,
      razorpay_signature: signature
    });
  };
};
`;
}

test.describe("Payments checkout (local proof)", () => {
  test.skip(!PAYMENTS_E2E, "Set E2E_PAYMENTS=1 with local Razorpay stub env to run.");
  test.describe.configure({ mode: "serial" });

  test.beforeAll(async () => {
    if (!PAYMENTS_E2E) return;

    stubServer = http.createServer((req, res) => {
      if (req.method === "POST" && req.url?.startsWith("/v1/orders")) {
        let body = "";
        req.on("data", (chunk) => {
          body += chunk;
        });
        req.on("end", () => {
          stubOrderCounter += 1;
          const parsed = body ? JSON.parse(body) : {};
          res.writeHead(200, { "Content-Type": "application/json" });
          res.end(
            JSON.stringify({
              id: `order_e2e_${Date.now()}_${stubOrderCounter}`,
              amount: parsed.amount,
              currency: parsed.currency || "INR",
              status: "created",
            }),
          );
        });
        return;
      }
      res.writeHead(404, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ error: "not found" }));
    });

    await new Promise<void>((resolve, reject) => {
      stubServer!.once("error", reject);
      stubServer!.listen(STUB_PORT, "127.0.0.1", resolve);
    });

    for (const slug of [COHORT_SUCCESS, COHORT_ERROR, COHORT_API]) {
      const response = await fetch(`${BACKEND_URL}/api/cohorts/${slug}`);
      if (!response.ok) {
        throw new Error(
          `Missing e2e paid cohort "${slug}". Seed it with the issue #226 seed script first.`,
        );
      }
      const data = await response.json();
      const paidPlan = (data.pricingPlans || []).find(
        (plan: { total: number }) => plan.total > 0,
      );
      if (!paidPlan) {
        throw new Error(`Cohort "${slug}" has no paid pricing plan.`);
      }
    }
  });

  test.afterAll(async () => {
    if (stubServer) {
      await new Promise<void>((resolve) => stubServer!.close(() => resolve()));
      stubServer = undefined;
    }
  });

  test("anonymous order and verify requests are rejected", async () => {
    const orderRes = await fetch(`${BACKEND_URL}/api/payments/order`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ cohortId: COHORT_SUCCESS, planId: "upfront" }),
    });
    expect(orderRes.status).toBe(401);

    const verifyRes = await fetch(`${BACKEND_URL}/api/payments/verify`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        razorpay_order_id: "order_x",
        razorpay_payment_id: "pay_x",
        razorpay_signature: "sig_x",
      }),
    });
    expect(verifyRes.status).toBe(401);
  });

  test("paid checkout enrolls, verifies, redirects to hub, and shows on dashboard", async ({
    page,
  }) => {
    await page.route("https://checkout.razorpay.com/v1/checkout.js", (route) =>
      route.fulfill({
        contentType: "application/javascript",
        body: stubCheckoutScript("pay_e2e_ui", false),
      }),
    );

    await page.goto(`/cohort/${COHORT_SUCCESS}`);
    await page.getByRole("button", { name: "Enroll Now" }).first().click();
    await expect(page.getByRole("heading", { name: "Confirm Enrollment" })).toBeVisible();
    await page.getByRole("button", { name: "Confirm Enrollment" }).click();

    await expect(page).toHaveURL(new RegExp(`/cohort/${COHORT_SUCCESS}/hub`), {
      timeout: 20000,
    });
    await expect(page.locator("body")).not.toBeEmpty();
    await saveProofShot(page, "04-after-payment-redirect-hub.png");

    const checkRes = await fetch(
      `${BACKEND_URL}/api/enrollments/check?cohortId=${COHORT_SUCCESS}`,
      { headers: authHeaders() },
    );
    expect(checkRes.status).toBe(200);
    const check = await checkRes.json();
    expect(check.enrolled).toBe(true);
    expect(check.enrollment.status).toBe("active");
    expect(check.enrollment.paymentId).toBe("pay_e2e_ui");

    await page.goto("/dashboard");
    await expect(page.getByText("Issue226 Paid UI Cohort").first()).toBeVisible({
      timeout: 15000,
    });
    await saveProofShot(page, "05-after-dashboard-paid-cohort.png");
  });

  test("invalid signature shows the failure state and grants no access", async ({ page }) => {
    await page.route("https://checkout.razorpay.com/v1/checkout.js", (route) =>
      route.fulfill({
        contentType: "application/javascript",
        body: stubCheckoutScript("pay_e2e_bad", true),
      }),
    );

    await page.goto(`/cohort/${COHORT_ERROR}`);
    await page.getByRole("button", { name: "Enroll Now" }).first().click();
    await expect(page.getByRole("heading", { name: "Confirm Enrollment" })).toBeVisible();
    await page.getByRole("button", { name: "Confirm Enrollment" }).click();

    await expect(page.getByRole("heading", { name: "Enrollment Failed" })).toBeVisible({
      timeout: 15000,
    });
    await expect(page.getByText("Invalid payment signature")).toBeVisible();
    await expect(page).not.toHaveURL(new RegExp(`/cohort/${COHORT_ERROR}/hub`));
    await saveProofShot(page, "06-after-payment-error.png");

    const checkRes = await fetch(
      `${BACKEND_URL}/api/enrollments/check?cohortId=${COHORT_ERROR}`,
      { headers: authHeaders() },
    );
    const check = await checkRes.json();
    expect(check.enrolled).toBe(false);
  });

  test("signed webhook enrolls the user when the browser never calls verify", async () => {
    const orderRes = await fetch(`${BACKEND_URL}/api/payments/order`, {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify({ cohortId: COHORT_ERROR, planId: "upfront" }),
    });
    expect(orderRes.status).toBe(201);
    const order = await orderRes.json();
    expect(order.providerOrderId).toMatch(/^order_e2e_/);

    const payload = {
      id: `evt_e2e_${Date.now()}`,
      event: "payment.captured",
      payload: {
        payment: {
          entity: {
            id: "pay_e2e_webhook",
            order_id: order.providerOrderId,
            amount: order.amountPaise,
            currency: order.currency,
          },
        },
      },
    };
    const rawBody = JSON.stringify(payload);
    const webhookRes = await fetch(`${BACKEND_URL}/api/payments/webhook`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Razorpay-Signature": sign(rawBody),
      },
      body: rawBody,
    });
    expect(webhookRes.status).toBe(200);
    expect((await webhookRes.json()).status).toBe("processed");

    const checkRes = await fetch(
      `${BACKEND_URL}/api/enrollments/check?cohortId=${COHORT_ERROR}`,
      { headers: authHeaders() },
    );
    const check = await checkRes.json();
    expect(check.enrolled).toBe(true);
    expect(check.enrollment.status).toBe("active");
    expect(check.enrollment.paymentId).toBe("pay_e2e_webhook");
  });

  test("API order ignores client amount, rejects bad signature, and replay is idempotent", async () => {
    const orderRes = await fetch(`${BACKEND_URL}/api/payments/order`, {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify({
        cohortId: COHORT_API,
        planId: "upfront",
        amount: 1,
      }),
    });
    expect(orderRes.status).toBe(201);
    const order = await orderRes.json();
    expect(order.amountPaise).toBe(118000);

    const badVerify = await fetch(`${BACKEND_URL}/api/payments/verify`, {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify({
        razorpay_order_id: order.providerOrderId,
        razorpay_payment_id: "pay_e2e_api",
        razorpay_signature: "bad-signature",
      }),
    });
    expect(badVerify.status).toBe(400);

    const validPayload = {
      razorpay_order_id: order.providerOrderId,
      razorpay_payment_id: "pay_e2e_api",
      razorpay_signature: sign(`${order.providerOrderId}|pay_e2e_api`),
    };
    const firstRes = await fetch(`${BACKEND_URL}/api/payments/verify`, {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify(validPayload),
    });
    expect(firstRes.status).toBe(200);
    const first = await firstRes.json();
    expect(first.success).toBe(true);
    expect(first.redirectUrl).toBe(`/cohort/${COHORT_API}/hub`);
    expect(first.enrollment.status).toBe("active");

    const replayRes = await fetch(`${BACKEND_URL}/api/payments/verify`, {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify(validPayload),
    });
    expect(replayRes.status).toBe(200);
    const replay = await replayRes.json();
    expect(replay).toEqual(first);

    await expect
      .poll(async () => {
        const res = await fetch(
          `${BACKEND_URL}/api/enrollments/check?cohortId=${COHORT_API}`,
          { headers: authHeaders() },
        );
        return (await res.json()).enrollment?.status;
      })
      .toBe("active");
  });
});
