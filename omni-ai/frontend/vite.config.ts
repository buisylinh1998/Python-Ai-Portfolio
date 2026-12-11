import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// dev: VITE_API_URL mặc định trỏ thẳng backend :8000 (CORS đã cho phép :5173)
// build: VITE_API_URL=/api → nginx proxy sang app:8000 (xem Dockerfile.frontend)
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
  },
});
