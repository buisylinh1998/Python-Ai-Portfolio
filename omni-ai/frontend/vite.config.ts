import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// dev: VITE_API_URL mặc định trỏ thẳng backend :8000 (CORS đã cho phép :5173)
// build: VITE_API_URL=/api → nginx proxy sang app:8000 (xem Dockerfile.frontend)
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // DEV PROXY: các prefix API → backend (mặc định :8001 của omni compose).
    // Same-origin như production (nginx proxy) → không bao giờ gặp CORS.
    proxy: Object.fromEntries(
      ["auth", "chat", "tools", "research", "rag", "data", "memory", "agent", "documents", "stats", "health"].map(
        (p) => [`/${p}`, { target: process.env.VITE_BACKEND || "http://localhost:8001", changeOrigin: true }]
      )
    ),
  },
});
