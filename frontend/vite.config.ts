import tailwind from "@tailwindcss/vite";
import { defineConfig } from "vite";
export default defineConfig({
  plugins: [tailwind()],
  server: {
    proxy: { "/api": { target: "http://127.0.0.1:8010", timeout: 215000 } },
  },
});
