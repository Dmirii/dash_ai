import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { langRoutes } from "./vite-plugins/lang-routes.ts";

// Base path is injected by CI. The site is served from the custom domain root
// (aidx.space), so CI passes "/"; the GitHub Pages mirror /<repo>/ still works
// because every asset is requested relative to this base.
// Locally it stays "/" so the dev server is predictable.
const base = process.env.VITE_BASE || "/";

export default defineConfig({
  base,
  plugins: [react(), tailwindcss(), langRoutes()],
  build: {
    target: "es2022",
    cssMinify: true,
    // Two entry points: the dashboard itself, and the small embed page that
    // third-party sites iframe. The embed must not pull in React or Tailwind.
    rollupOptions: {
      input: {
        main: "index.html",
        embed: "embed/index.html",
      },
    },
  },
  server: {
    host: "0.0.0.0",
    port: 5173,
    strictPort: true,
    allowedHosts: true,
  },
});
