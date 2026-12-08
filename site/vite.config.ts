import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { langRoutes } from "./vite-plugins/lang-routes.ts";

// Base path is injected by CI (GitHub Pages serves from /<repo>/).
// Locally it stays "/" so the dev server is predictable.
const base = process.env.VITE_BASE || "/";

export default defineConfig({
  base,
  plugins: [react(), tailwindcss(), langRoutes()],
  build: {
    target: "es2022",
    cssMinify: true,
  },
  server: {
    host: "0.0.0.0",
    port: 5173,
    strictPort: true,
    allowedHosts: true,
  },
});
