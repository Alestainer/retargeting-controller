import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "node:path";
import { fileURLToPath } from "node:url";

const webDirectory = fileURLToPath(new URL(".", import.meta.url));

export default defineConfig({
  base: process.env.VITE_BASE_PATH ?? "/",
  plugins: [react()],
  server: {
    fs: {
      allow: [path.resolve(webDirectory, "..")],
    },
  },
  assetsInclude: ["**/*.wasm", "**/*.xml"],
});
