import { expect, test } from "@playwright/test";

// FR-1: a client logs in and lands on their dashboard (uses seed_demo accounts).
test("client login goes to the dashboard", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Email").fill("ahmad@demo.jo");
  await page.getByLabel("Password").fill("demo12345");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
});
