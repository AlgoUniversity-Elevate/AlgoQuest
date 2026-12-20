// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
/// <reference types="vitest" />
import { defineConfig } from "vitest/config";
import path from "path";

export default defineConfig({
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./app/__tests__/setup.ts"],
    include: ["app/**/__tests__/**/*.{test,spec}.{ts,tsx}"],
    exclude: ["node_modules", "build", ".cache"],
    coverage: {
      provider: "v8",
      reporter: ["text", "html", "lcov", "json-summary"],
      reportsDirectory: "../testing/coverage/frontend",
      include: ["app/**/*.{ts,tsx}"],
      exclude: [
        "app/**/__tests__/**",
        "app/**/*.test.{ts,tsx}",
        "app/**/*.spec.{ts,tsx}",
        "app/welcome/**",
        "app/root.tsx",
        "app/entry.client.tsx",
        "app/entry.server.tsx",
        "app/lib/analytics.ts",
        "app/lib/device.ts",
        "app/lib/api.ts",
      ],
    },
  },
  resolve: {
    alias: {
      "~": path.resolve(__dirname, "./app"),
    },
  },
});
