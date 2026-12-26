// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0

export interface RazorpayOrderData {
  orderId: string;
  providerOrderId: string;
  amountPaise: number;
  currency: string;
  keyId?: string;
}

export interface RazorpayCheckoutResult {
  razorpay_order_id: string;
  razorpay_payment_id: string;
  razorpay_signature: string;
}

interface RazorpayHandlerResponse {
  razorpay_payment_id: string;
  razorpay_order_id?: string;
  razorpay_signature: string;
}

interface RazorpayOptions {
  key: string;
  amount: number;
  currency: string;
  order_id: string;
  name: string;
  description?: string;
  prefill?: {
    name?: string;
    email?: string;
    contact?: string;
  };
  handler: (response: RazorpayHandlerResponse) => void;
  modal?: {
    ondismiss?: () => void;
  };
}

interface RazorpayInstance {
  open: () => void;
}

declare global {
  interface Window {
    Razorpay?: new (options: RazorpayOptions) => RazorpayInstance;
  }
}

const RAZORPAY_SCRIPT_URL = "https://checkout.razorpay.com/v1/checkout.js";

let scriptPromise: Promise<void> | null = null;

export class RazorpayDismissedError extends Error {
  constructor() {
    super("Payment was cancelled. Please try again.");
    this.name = "RazorpayDismissedError";
  }
}

/**
 * Lazy-load the Razorpay checkout script once. No network request happens until
 * a paid checkout actually starts.
 */
export function loadRazorpayScript(): Promise<void> {
  if (typeof window === "undefined" || typeof document === "undefined") {
    return Promise.reject(new Error("Razorpay checkout requires a browser."));
  }
  if (window.Razorpay) {
    return Promise.resolve();
  }
  if (!scriptPromise) {
    scriptPromise = new Promise<void>((resolve, reject) => {
      const script = document.createElement("script");
      script.src = RAZORPAY_SCRIPT_URL;
      script.async = true;
      script.onload = () => resolve();
      script.onerror = () => {
        scriptPromise = null;
        script.remove();
        reject(new Error("Could not load the payment checkout."));
      };
      document.body.appendChild(script);
    });
  }
  return scriptPromise;
}

/**
 * Open Razorpay Checkout with the server-priced order and resolve with the
 * signed checkout result. The amount and order id always come from the server.
 */
export async function openRazorpayCheckout(
  order: RazorpayOrderData,
  options: {
    name: string;
    description?: string;
    prefill?: { name?: string; email?: string; contact?: string };
  },
): Promise<RazorpayCheckoutResult> {
  await loadRazorpayScript();
  const Razorpay = window.Razorpay;
  if (!Razorpay) {
    throw new Error("Payment checkout is unavailable.");
  }

  const key =
    order.keyId ||
    (import.meta.env.VITE_RAZORPAY_KEY_ID as string | undefined) ||
    "";
  if (!key) {
    throw new Error("Payment checkout is not configured.");
  }
  if (!order.providerOrderId || order.amountPaise <= 0) {
    throw new Error("Invalid payment order.");
  }

  return new Promise((resolve, reject) => {
    const checkout = new Razorpay({
      key,
      amount: order.amountPaise,
      currency: order.currency,
      order_id: order.providerOrderId,
      name: options.name,
      description: options.description,
      prefill: options.prefill,
      handler: (response) => {
        resolve({
          razorpay_order_id: order.providerOrderId,
          razorpay_payment_id: response.razorpay_payment_id,
          razorpay_signature: response.razorpay_signature,
        });
      },
      modal: {
        ondismiss: () => reject(new RazorpayDismissedError()),
      },
    });
    checkout.open();
  });
}
