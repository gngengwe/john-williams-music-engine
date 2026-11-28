import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Local mode (default): served by `python -m engine serve`; dev proxies /api to 8765.
// Static mode (`--mode static`, reads .env.static): Cloudflare Pages build that reads
// public/snapshot.json (precomputed by `python -m engine snapshot`).
export default defineConfig(({ mode }) => ({
  plugins: [react()],
  build: { outDir: mode === "static" ? "dist-static" : "dist", chunkSizeWarningLimit: 700 },
  server: { host: "127.0.0.1", port: 5173, proxy: { "/api": "http://127.0.0.1:8765" } },
}));
