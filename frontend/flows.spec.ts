/// <reference types="node" />
import { test, expect } from "@playwright/test";
test("village search, resolution, GPS denial, keyboard fallback and units", async ({
  page: p,
}) => {
  await p.addInitScript(() =>
    Object.defineProperty(navigator, "geolocation", {
      value: { getCurrentPosition: (_: unknown, deny: () => void) => deny() },
    }),
  );
  const village = {
    id: "a".repeat(64),
    district: "Ramanagara",
    display_name: "Bidadi, Ramanagara, Karnataka",
    name: "Bidadi",
    latitude: 12.8,
    longitude: 77.4,
  };
  await p.route("**/api/locations/search*", (r) =>
    r.fulfill({ json: [village] }),
  );
  await p.route("**/api/locations/resolve*", (r) =>
    r.fulfill({ json: village }),
  );
  await p.route("**/api/recommendation", (r) =>
    r.fulfill({ status: 409, json: { detail: "busy" } }),
  );
  await p.goto("/#/analyse");
  await p.locator("[name=crop]").selectOption("Beans");
  await p.locator("[name=quantity]").fill("2.5");
  await p.getByLabel("Unit").selectOption("q");
  await p.getByLabel("District", { exact: true }).selectOption("Ramanagara");
  await p.getByLabel("Village, town or city").fill("Bid");
  await p.getByText(village.display_name).click();
  await expect(
    p.getByText("Approximate village centre", { exact: true }),
  ).toBeVisible();
  const pending = p.waitForRequest("**/api/recommendation");
  await p.getByText("Find the best mandi").click();
  expect((await pending).postDataJSON()).toMatchObject({
    farmer_coordinates: [12.8, 77.4],
    farmer_district: "Ramanagara",
    farmer_location: "Bidadi",
    quantity_quintals: 2.5,
  });
  await expect(p.getByRole("alert")).toContainText("Another analysis");
  await p.getByText("Use GPS", { exact: true }).click();
  await expect(p.getByText(/GPS denied/)).toBeVisible();
  await p.unroute("**/api/locations/search*");
  await p.route("**/api/locations/search*", (r) => r.abort());
  await p.getByLabel("Village, town or city").fill("Bidadi village");
  await expect(p.getByText(/Search unavailable/)).toBeVisible();
  await p.locator(".leaflet-container").press("Enter");
  await expect(p.getByText("Location selected")).toBeVisible();
});
test("language, keyboard and market data across device sizes", async ({
  page: p,
}) => {
  await p.goto("/");
  await p.getByLabel("English / ಕನ್ನಡ").selectOption("kn");
  for (const width of [360, 390, 768, 1366, 1440]) {
    await p.setViewportSize({ width, height: 844 });
    await p.evaluate(() => document.fonts.ready);
    expect(await p.evaluate(() => document.documentElement.scrollWidth)).toBe(
      width,
    );
    if (width === 390) await p.screenshot({ path: "test-results/kannada.png" });
  }
  await p.locator('nav a[href="#/markets"]').press("Enter");
  await expect(p.locator("article").first()).toBeVisible({ timeout: 15000 });
  await expect(p.locator("main")).not.toContainText(
    /Market insights|Historical prices|Select|Last recorded/,
  );
  await p.locator('nav a[href="#/analyse"]').press("Enter");
  await p.locator("details summary").click();
  await expect(p.locator("main")).not.toContainText(
    /Storage|Enter a|travel|Quantity|Kilograms|District|Village/,
  );
});
test("simulated empty result shows distinct warnings", async ({ page: p }) => {
  await p.goto("/#/demo");
  await p.getByText(/No eligible market/).click();
  await expect(p.locator(".verdict")).toContainText(
    "No eligible selling options",
    { timeout: 20000 },
  );
  await expect(p.getByText(/Stale forecasts/)).toBeVisible();
  await expect(p.locator("main > .warn").filter({hasText:/Includes historical fallback/})).toHaveCount(0);
});
test("SDK OTP, profile, isolated history and logout with provider fixtures", async ({
  page: p,
}) => {
  test.skip(
    process.env.MM_AUTH_FIXTURE !== "1",
    "Run with test-only frontend environment",
  );
  await p.route("**/api/config", (r) =>
    r.fulfill({ json: { accounts: true } }),
  );
  const user = {
    id: "00000000-0000-4000-8000-000000000001",
    aud: "authenticated",
    phone: "919876543210",
    app_metadata: {},
    user_metadata: {},
  };
  await p.route("https://example.invalid/auth/v1/**", (r) =>
    r.fulfill({
      json: r.request().url().includes("/verify")
        ? {
            access_token: "verified-test",
            refresh_token: "test",
            expires_in: 3600,
            token_type: "bearer",
            user,
          }
        : {},
    }),
  );
  let profile: any = null;
  await p.route("**/api/profile", async (r) => {
    expect(r.request().headers().authorization).toBe("Bearer verified-test");
    if (r.request().method() === "PUT") profile = r.request().postDataJSON();
    await r.fulfill({
      contentType: "application/json",
      body: JSON.stringify(profile),
    });
  });
  await p.route("**/api/account/history", (r) =>
    r.fulfill({ json: { items: [], available: true } }),
  );
  await p.goto("/#/farm");
  await p.getByLabel(/Mobile number/).fill("9876543210");
  await p.getByText("Send OTP").click();
  await p.getByLabel("Code sent by SMS").fill("123456");
  await p.getByRole("button", { name: "Sign in" }).click();
  await p.getByLabel("Farmer name").fill("Test");
  await p.getByText("Save profile").click();
  await expect(p.getByText("Saved", { exact: true })).toBeVisible();
  expect(profile).toMatchObject({
    farmer_name: "Test",
    location_consent: false,
    latitude: null,
  });
  await p.locator('nav a[href="#/history"]').click();
  await expect(p.getByText("No analyses yet.")).toBeVisible();
  await p.locator('nav a[href="#/farm"]').click();
  await p.getByText("Sign out").click();
  await expect(p.locator(".tools")).toContainText("Guest");
  expect(
    await p.evaluate(() => sessionStorage.getItem("mmAccount")),
  ).toBeNull();
});
test("no profit stays distinct and mismatched expenses stay hidden", async ({
  page: p,
}) => {
  await p.route("**/api/recommendation", async (r) => {
    const res = await r.fetch(),
      d = await res.json();
    d.analytical_result.status = "NO_PROFITABLE_SELLING_OPTIONS";
    d.analytical_result.best_selling_option = null;
    d.analytical_result.ranked_selling_options = [];
    d.analytical_result.best_lower_risk_option = null;
    await r.fulfill({ json: d });
  });
  await p.goto("/#/demo");
  await p.getByText(/Sell immediately/).click();
  await expect(p.locator(".verdict")).toContainText(
    "No profitable selling options",
    { timeout: 20000 },
  );
  await p.locator("footer a").click();
  await p.unroute("**/api/recommendation");
  await p.route("**/api/recommendation", async (r) => {
    const d = await (await r.fetch()).json();
    for (const c of Object.values(d.breakdown) as any[]) c.total_cost += 100;
    await r.fulfill({ json: d });
  });
  await p.getByText(/Sell immediately/).click();
  await p.getByRole("button", { name: "Expenses", exact: true }).click();
  await expect(p.locator("main")).not.toContainText("Handling");
});
