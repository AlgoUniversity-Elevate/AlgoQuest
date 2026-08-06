import { reactRouter } from "@react-router/dev/vite";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "vite";
import tsconfigPaths from "vite-tsconfig-paths";

const DJANGO_BACKEND = process.env.VITE_API_BASE_URL || "http://localhost:8000";

export default defineConfig({
  plugins: [tailwindcss(), reactRouter(), tsconfigPaths()],
  server: {
    proxy: {
      "/api": {
        target: DJANGO_BACKEND,
        changeOrigin: true,
      },
      "/media": {
        target: DJANGO_BACKEND,
        changeOrigin: true,
      },
    },
  },
});
