import { test, expect } from "@playwright/test";
test("farmer journey", async ({ page: p }) => {
  const errors: string[] = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.goto("/");
  await p.evaluate(() => document.fonts.ready);
  await p.screenshot({ path: "test-results/home.png" });
  await p.getByText("Find the best mandi").click();
  await p.locator("[name=crop]").selectOption("Tomato");
  await p.getByLabel("District", { exact: true }).selectOption("Ramanagara");
  await p.getByLabel("Village, town or city").fill("Ramanagara");
  await p.locator("[name=quantity]").fill("100");
  await p.locator(".leaflet-container").click({ position: { x: 415, y: 243 } });
  await expect(p.getByText("Location selected")).toBeVisible();
  const req = p.waitForRequest("**/api/recommendation");
  await p.getByRole("button", { name: "Find the best mandi" }).click();
  const body = (await req).postDataJSON();
  expect(body.quantity_quintals).toBe(1);
  expect(body.harvest_date).toBeNull();
  expect(body.farmer_coordinates).toHaveLength(2);
  expect(body.daily_spoilage_rate).toBe(0.02);
  await expect(p.getByRole("status").first()).toBeVisible();
  await expect(p.locator(".verdict")).toBeVisible({ timeout: 65000 });
  await p.getByRole("button", { name: "Mandis", exact: true }).click();
  await expect(p.locator(".leaflet-container")).toBeVisible();
  await p.getByRole("button", { name: "Price forecast" }).click();
  await expect(p.locator(".js-plotly-plot").first()).toBeVisible();
  await p.locator('nav a[href="#/history"]').click();
  await expect(p.locator("article").first()).toContainText("Tomato");
  expect(errors).toEqual([]);
});
test("mobile and failure", async ({ page: p }) => {
  await p.setViewportSize({ width: 390, height: 844 });
  await p.goto("/");
  await p.evaluate(() => document.fonts.ready);
  await p.screenshot({ path: "test-results/mobile.png" });
  await p.locator(".demo").click();
  await p.route("**/api/recommendation", (r) =>
    r.fulfill({ status: 503, json: { detail: "Routing unavailable" } }),
  );
  await p.getByText(/Sell immediately/).click();
  await expect(p.getByRole("alert")).toContainText("Routing unavailable");
  await p.unroute("**/api/recommendation");
  await p.getByText(/Lower-risk alternative/).click();
  await expect(p.locator(".verdict")).toContainText("Wait and sell", {
    timeout: 20000,
  });
  await expect(p.locator(".banner")).toContainText("Simulated");
  await p.screenshot({ path: "test-results/mobile-result.png" });
  for (const name of [
    "Expenses",
    "Risk",
    "Price forecast",
    "Mandis",
    "Decision",
  ]) {
    await p.getByRole("button", { name, exact: true }).click();
    if (name === "Expenses")
      await expect(
        p.locator(".js-plotly-plot .barlayer path").first(),
      ).toBeVisible();
    if (name === "Risk")
      await expect(p.getByRole("heading", { name: "Channapatna APMC · LOW", exact: true })).toBeVisible();
    expect(await p.evaluate(() => document.documentElement.scrollWidth)).toBe(
      390,
    );
  }
  await p.locator("summary").filter({ hasText: "Demo workflow" }).click();
  await expect(p.getByText(/integrated_search/)).toBeVisible();
  await p.getByLabel("English / ಕನ್ನಡ").selectOption("kn");
  await expect(p.locator(".verdict")).toContainText("ಕಾದು ಮಾರಿ");
  await p.locator('nav a[href="#/history"]').click();
  await expect(p.locator("article").first()).toContainText("ಮಾದರಿ");
});
