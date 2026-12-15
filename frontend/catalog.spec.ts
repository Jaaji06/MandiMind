import { test, expect } from "@playwright/test";
test("Kannada catalog labels preserve IDs and selections", async ({page}) => {
  await page.route("**/api/config", r => r.fulfill({json:{accounts:false}}));
  await page.route("**/api/markets?*", r => r.fulfill({json:[]}));
  await page.goto("/#/analyse");
  const language = page.getByLabel("English / ಕನ್ನಡ");
  const crop = page.locator("select[name=crop]");
  const district = page.locator('select:has(option[value="Haveri"])');
  await crop.selectOption("Maize");
  await district.selectOption("Haveri");
  await language.selectOption("kn");
  for (const field of [crop,district]) {
    const labels = await field.locator('option:not([value=""])').allTextContents();
    expect(labels.length).toBeGreaterThan(0);
    for (const label of labels) expect(label).toMatch(/[ಅ-೯]/);
  }
  await expect(crop).toHaveValue("Maize");
  await expect(district).toHaveValue("Haveri");
  await expect(crop.locator("option:checked")).toHaveText("ಮೆಕ್ಕೆಜೋಳ");
  await expect(district.locator("option:checked")).toHaveText("ಹಾವೇರಿ");
  await language.selectOption("en");
  await expect(crop.locator("option:checked")).toHaveText("Maize");
  await expect(district.locator("option:checked")).toHaveText("Haveri");
  await page.goto("/#/markets");
  await language.selectOption("kn");
  await expect(page.locator('option[value="Sweet Potato"]')).toHaveText("ಸಿಹಿ ಗೆಣಸು");
  await expect(district.locator('option[value="Ramanagara"]')).toHaveText("ರಾಮನಗರ");
});
