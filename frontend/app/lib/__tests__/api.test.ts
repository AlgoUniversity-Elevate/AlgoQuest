// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { describe, it, expect } from "vitest";
import { resolveApiBaseUrl } from "~/lib/api";

describe("resolveApiBaseUrl()", () => {
  it("preserves empty string on the browser for same-origin /api requests", () => {
    expect(resolveApiBaseUrl("", false)).toBe("");
  });

  it("uses localhost fallback on the browser when undefined", () => {
    expect(resolveApiBaseUrl(undefined, false)).toBe("http://localhost:8000");
  });

  it("preserves explicit API URL on the browser", () => {
    expect(resolveApiBaseUrl("https://api.example.com", false)).toBe("https://api.example.com");
  });

  it("uses INTERNAL_API_URL on SSR server when provided", () => {
    expect(resolveApiBaseUrl("", true, "http://127.0.0.1:8000")).toBe("http://127.0.0.1:8000");
  });

  it("falls back to localhost on SSR server when configured URL is empty", () => {
    expect(resolveApiBaseUrl("", true, undefined)).toBe("http://localhost:8000");
  });
});
