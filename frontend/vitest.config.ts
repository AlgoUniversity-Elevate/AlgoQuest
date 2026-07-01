import { defineConfig } from "vitest/config";
import tsconfigPaths from "vite-tsconfig-paths";

export default defineConfig({
  plugins: [tsconfigPaths()],
  server: {
    fs: {
      // Allow Vitest to load test files from the parent directory
      allow: [".."],
    },
  },
  test: {
    globals: true,
    environment: "jsdom",
    include: ["../testing/unit/**/*.test.ts"],
  },
});
