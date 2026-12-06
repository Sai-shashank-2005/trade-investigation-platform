import { expect, test } from "@playwright/test";

const ANALYST_PASSWORD = process.env.BOOTSTRAP_ANALYST_PASSWORD ?? "SentinelAnalyst!2026";

test.describe("Trade Sentinel AI End-to-End", () => {
  test("full surveillance workflow: auth, live trade, CSV upload, anomaly explanation, investigations, responsive", async ({
    page,
  }) => {
    const suffix = Date.now().toString().slice(-6);

    // 1. Login page & invalid auth error handling
    await page.goto("/");
    await expect(page.getByText("Trade Sentinel AI")).toBeVisible();
    await expect(page.locator(".badge-LOW", { hasText: "ok" })).toBeVisible({ timeout: 10_000 });

    await page.getByLabel("Username").fill("analyst");
    await page.getByLabel("Password").fill("wrong-password");
    await page.getByRole("button", { name: "Sign In" }).click();
    await expect(page.getByRole("alert")).toContainText(/invalid/i);

    // 2. Successful analyst login
    await page.getByLabel("Password").fill(ANALYST_PASSWORD);
    await page.getByRole("button", { name: "Sign In" }).click();
    await expect(page.getByText("Analyzed Trades")).toBeVisible();
    await expect(page.getByText("Held-Out F1")).toBeVisible();

    // 3. Live trade injection (Suspicious Preset) & anomaly explanation modal
    await page.getByRole("button", { name: /Monitor & Upload/i }).click();
    await page.getByRole("button", { name: "Suspicious Preset" }).click();
    const liveId = `E2E-LIVE-${suffix}`;
    await page.getByLabel("External Trade ID").fill(liveId);
    await page.getByRole("button", { name: "Submit Live Trade" }).click();

    await expect(page.getByText(liveId)).toBeVisible();
    await page.getByRole("button", { name: "Inspect Explanation" }).click();
    const dialog = page.getByRole("dialog");
    await expect(dialog).toBeVisible();
    await expect(dialog.getByText(/RULE_WASH_TRADE/)).toBeVisible();

    // 4. Create investigation case from anomaly modal
    await dialog.getByLabel("Case Title").fill(`E2E Case ${liveId}`);
    await dialog.getByRole("button", { name: "Create Investigation" }).click();
    await expect(dialog.getByText("Investigation case opened.")).toBeVisible();
    await dialog.getByRole("button", { name: "Close" }).click();

    // 5. CSV batch upload
    const csvContent = [
      "external_trade_id,account_id,symbol,asset_class,side,quantity,price,reference_price,jurisdiction,trade_timestamp,velocity_1h,order_to_trade_ratio,counterparty_risk,self_trade_ratio",
      `E2E-CSV-NORM-${suffix},ACC-201,AAPL,EQUITY,BUY,30,225,224.8,US,2026-06-02T15:00:00Z,2,1.2,0.1,0.0`,
      `E2E-CSV-ANOM-${suffix},ACC-888,BTC-USD,CRYPTO,SELL,25,112000,95000,BVI,2026-06-02T02:30:00Z,35,28,0.92,0.75`,
    ].join("\n");

    await page.locator("#csv-upload-input").setInputFiles({
      name: "e2e_batch.csv",
      mimeType: "text/csv",
      buffer: Buffer.from(csvContent, "utf-8"),
    });
    await page.getByRole("button", { name: "Upload & Analyze CSV" }).click();
    await expect(page.getByText(/Batch Result: e2e_batch\.csv/i)).toBeVisible();
    await expect(page.getByText(/Inserted:\s*2/i)).toBeVisible();

    // 6. Transaction history & filter check
    await page.getByRole("button", { name: /^Transactions$/i }).click();
    await page.getByLabel("Search ID / Account / Symbol").fill(`E2E-CSV-ANOM-${suffix}`);
    await expect(page.getByRole("cell", { name: `E2E-CSV-ANOM-${suffix}` })).toBeVisible();

    // 7. Investigations tab & status update + audit log check
    await page.getByRole("button", { name: /^Investigations$/i }).click();
    await expect(page.getByText(`E2E Case ${liveId}`)).toBeVisible();
    const firstSelect = page.locator("select[aria-label^='Status for investigation']").first();
    await firstSelect.selectOption("in_review");
    await expect(firstSelect).toHaveValue("in_review");
    await expect(page.getByText("INVESTIGATION_UPDATED").first()).toBeVisible();

    // 8. Responsive mobile layout check (375x812)
    await page.setViewportSize({ width: 375, height: 812 });
    await page.getByRole("button", { name: /^Overview$/i }).click();
    await expect(page.getByText("Analyzed Trades")).toBeVisible();
    const hasHorizontalOverflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 2
    );
    expect(hasHorizontalOverflow).toBe(false);
  });
});
