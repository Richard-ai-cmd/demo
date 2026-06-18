import { expect, test } from "@playwright/test";

test("MVP shell exposes home and create", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("GameWeb").first()).toBeVisible();
  await page.getByRole("link", { name: /create/i }).click();
  await expect(page.getByRole("button", { name: /generate/i })).toBeVisible();
});
