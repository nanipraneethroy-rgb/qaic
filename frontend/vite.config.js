import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// envDir ".." lets the frontend read the single .env at the repo root.
// Only variables starting with VITE_ are exposed to the browser.
export default defineConfig({
  plugins: [react()],
  envDir: "..",
  server: {
    port: 5173,
    strictPort: true,
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
});
