import { test, expect } from "@playwright/test";
test("390px guest journey and language persistence", async ({ page: p }) => {
  await p.setViewportSize({ width: 390, height: 844 });
  await p.route("**/api/config", (r) =>
    r.fulfill({ json: { accounts: false } }),
  );
  await p.goto("/");
  await p.getByText("Find the best mandi").click();
  await p.locator("select[name=crop]").selectOption("Tomato");
  await expect(p.getByLabel(/Latitude|Longitude/)).toHaveCount(0);
  await p.getByLabel("English / ಕನ್ನಡ").selectOption("kn");
  await p.reload();
  await expect(p.locator("html")).toHaveAttribute("lang", "kn");
  await expect(p.locator("h1")).toContainText("ಬೆಳೆ");
  await p.locator("nav a").last().click();
  await expect(p.getByText(/ಫೋನ್ ಖಾತೆ/)).toBeVisible();
  expect(await p.evaluate(() => document.documentElement.scrollWidth)).toBe(
    390,
  );
});
