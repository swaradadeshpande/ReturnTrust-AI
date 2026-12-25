import path from "node:path";
import { defineConfig } from "vitest/config";

// Runs the real TypeScript service layer against a LIVE backend (see README).
export default defineConfig({
  resolve: { alias: { "@": path.resolve(import.meta.dirname, "src") } },
  test: {
    globals: true,
    environment: "node",
    include: ["src/**/*.integration.test.ts"],
    testTimeout: 60_000,
  },
});
