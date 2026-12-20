// End-to-end tests. Owned by Zaid. Needs the backend (with seed data) and `npm run dev` running.
// First time: npx playwright install chromium
import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./tests/e2e",
  use: { baseURL: "http://localhost:5173" },
});
