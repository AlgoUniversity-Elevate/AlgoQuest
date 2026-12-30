// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";

type RazorpayModule = typeof import("~/lib/razorpay");

const serverOrder = {
  orderId: "local-order-1",
  providerOrderId: "order_server_123",
  amountPaise: 118000,
  currency: "INR",
  keyId: "rzp_test_public",
};

let mod: RazorpayModule;
let originalRazorpay: Window["Razorpay"];

beforeEach(async () => {
  vi.resetModules();
  document.body.innerHTML = "";
  originalRazorpay = window.Razorpay;
  delete window.Razorpay;
  mod = await import("~/lib/razorpay");
});

afterEach(() => {
  window.Razorpay = originalRazorpay;
  document.body.innerHTML = "";
});

describe("Razorpay checkout helper", () => {
  it("loads the checkout script lazily and only once", async () => {
    expect(document.querySelectorAll("script").length).toBe(0);

    const first = mod.loadRazorpayScript();
    const second = mod.loadRazorpayScript();

    const scripts = document.querySelectorAll("script");
    expect(scripts.length).toBe(1);
    expect(scripts[0].src).toBe("https://checkout.razorpay.com/v1/checkout.js");

    scripts[0].dispatchEvent(new Event("load"));
    await Promise.all([first, second]);
    expect(document.querySelectorAll("script").length).toBe(1);
  });

  it("does not inject the script when Razorpay is already present", async () => {
    window.Razorpay = vi.fn() as unknown as Window["Razorpay"];
    await mod.loadRazorpayScript();
    expect(document.querySelectorAll("script").length).toBe(0);
  });

  it("uses server-priced order values and resolves with the signed result", async () => {
    let capturedOptions: Record<string, unknown> | undefined;
    const open = vi.fn();
    class RazorpayMock {
      constructor(options: Record<string, unknown>) {
        capturedOptions = options;
      }
      open = open;
    }
    window.Razorpay = RazorpayMock as unknown as Window["Razorpay"];

    const checkoutPromise = mod.openRazorpayCheckout(serverOrder, {
      name: "Paid Cohort",
      description: "Upfront Plan",
      prefill: { name: "Test User", email: "test@example.com" },
    });

    await vi.waitFor(() => expect(open).toHaveBeenCalled());
    expect(capturedOptions).toBeDefined();
    expect(capturedOptions!.key).toBe("rzp_test_public");
    expect(capturedOptions!.order_id).toBe("order_server_123");
    expect(capturedOptions!.amount).toBe(118000);
    expect(capturedOptions!.currency).toBe("INR");
    expect(capturedOptions!.name).toBe("Paid Cohort");

    const handler = capturedOptions!.handler as (response: {
      razorpay_payment_id: string;
      razorpay_signature: string;
    }) => void;
    handler({
      razorpay_payment_id: "pay_test_1",
      razorpay_signature: "sig_test_1",
    });

    await expect(checkoutPromise).resolves.toEqual({
      razorpay_order_id: "order_server_123",
      razorpay_payment_id: "pay_test_1",
      razorpay_signature: "sig_test_1",
    });
  });

  it("rejects cleanly when the user dismisses checkout", async () => {
    let capturedOptions: Record<string, unknown> | undefined;
    class RazorpayMock {
      constructor(options: Record<string, unknown>) {
        capturedOptions = options;
      }
      open = vi.fn();
    }
    window.Razorpay = RazorpayMock as unknown as Window["Razorpay"];

    const checkoutPromise = mod.openRazorpayCheckout(serverOrder, {
      name: "Paid Cohort",
    });
    await vi.waitFor(() => expect(capturedOptions).toBeDefined());

    const modal = capturedOptions!.modal as { ondismiss: () => void };
    modal.ondismiss();

    await expect(checkoutPromise).rejects.toBeInstanceOf(mod.RazorpayDismissedError);
    await expect(checkoutPromise).rejects.toThrow("Payment was cancelled");
  });

  it("rejects when no public key is available", async () => {
    window.Razorpay = vi.fn() as unknown as Window["Razorpay"];
    await expect(
      mod.openRazorpayCheckout({ ...serverOrder, keyId: "" }, { name: "Paid Cohort" }),
    ).rejects.toThrow("Payment checkout is not configured");
  });

  it("rejects when the script fails to load", async () => {
    const promise = mod.loadRazorpayScript();
    const script = document.querySelector("script")!;
    script.dispatchEvent(new Event("error"));
    await expect(promise).rejects.toThrow("Could not load the payment checkout");
    expect(document.querySelectorAll("script").length).toBe(0);
  });
});
