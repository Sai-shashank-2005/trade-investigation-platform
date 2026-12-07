import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

const ANALYST_PASSWORD = process.env.BOOTSTRAP_ANALYST_PASSWORD ?? "SentinelAnalyst!2026";
const VIEWER_PASSWORD = process.env.BOOTSTRAP_VIEWER_PASSWORD ?? "SentinelViewer!2026";
const ADMIN_PASSWORD = process.env.BOOTSTRAP_ADMIN_PASSWORD ?? "SentinelAdmin!2026";

const CURRENT_DIR = path.dirname(fileURLToPath(import.meta.url));
const SCREENSHOT_DIR = path.resolve(CURRENT_DIR, "../../docs/screenshots/ux");
fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

async function dismissWelcomeIfOpen(page: Page) {
  const modalTitle = page.locator("#onboarding-welcome-title");
  await modalTitle.waitFor({ state: "visible", timeout: 2000 }).catch(() => undefined);
  const skipBtn = page.getByRole("button", { name: /Skip introduction/i });
  if (await skipBtn.isVisible()) {
    await skipBtn.click();
    await expect(skipBtn).toBeHidden();
  }
}

async function loginAs(page: Page, username: string, password: string) {
  await page.goto("/");
  await expect(page.locator(".badge-LOW", { hasText: "ok" })).toBeVisible({ timeout: 10_000 });
  await page.getByLabel("Username").fill(username);
  await page.getByLabel("Password", { exact: true }).fill(password);
  const obPromise = page.waitForResponse((res) => res.url().includes("/api/v1/onboarding/status"));
  await page.getByRole("button", { name: "Sign In" }).click();
  await obPromise;
  await dismissWelcomeIfOpen(page);
  await expect(page.getByText("Analyzed Trades")).toBeVisible({ timeout: 10_000 });
}

async function assertNoSeriousA11yViolations(page: Page, label: string) {
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();
  const severe = results.violations.filter(
    (v) => v.impact === "critical" || v.impact === "serious",
  );
  expect(severe, `Accessibility violations (${label}): ${JSON.stringify(severe, null, 2)}`).toEqual(
    [],
  );
}

test.describe("Trade Sentinel AI End-to-End", () => {
  test("authentication, onboarding skip/replay, live trade, CSV upload, anomaly explanation & investigation lifecycle", async ({
    page,
  }) => {
    const suffix = Date.now().toString().slice(-6);

    // 1. Login page, password toggle & invalid auth check
    await page.goto("/");
    await expect(
      page.getByRole("heading", { name: /Sign in to Trade Sentinel AI/i }),
    ).toBeVisible();
    await expect(page.locator(".badge-LOW", { hasText: "ok" })).toBeVisible({ timeout: 10_000 });
    await assertNoSeriousA11yViolations(page, "login-screen");
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, "01_login.png"), fullPage: true });

    await page.getByLabel("Username").fill("analyst");
    const pwField = page.locator("#login-password");
    await pwField.fill("wrong-password");
    await page.getByRole("button", { name: "Show password" }).click();
    await expect(pwField).toHaveAttribute("type", "text");
    await page.getByRole("button", { name: "Hide password" }).click();
    await expect(pwField).toHaveAttribute("type", "password");
    await page.getByRole("button", { name: "Sign In" }).click();
    await expect(page.getByRole("alert")).toContainText(/invalid/i);

    // 2. Login as analyst & test Welcome Reset -> Skip -> Reload persistence
    await pwField.fill(ANALYST_PASSWORD);
    const obPromise = page.waitForResponse((res) =>
      res.url().includes("/api/v1/onboarding/status"),
    );
    await page.getByRole("button", { name: "Sign In" }).click();
    await obPromise;
    await dismissWelcomeIfOpen(page);
    await expect(page.getByText("Analyzed Trades")).toBeVisible();
    await expect(page.getByText("Held-Out F1")).toBeVisible();

    await page.getByRole("button", { name: "Help", exact: true }).click();
    await page.getByRole("menuitem", { name: "Reset onboarding checklist" }).click();
    await expect(page.getByText(/Welcome, Surveillance Analyst/i)).toBeVisible();
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, "02_onboarding_welcome.png") });
    await page.getByRole("button", { name: "Skip introduction" }).click();
    await page.reload();
    await expect(page.getByText("Analyzed Trades")).toBeVisible();
    await expect(page.getByText(/Welcome, Surveillance Analyst/i)).toBeHidden();

    // Replay guided tour briefly & step through 2 stops
    await page.getByRole("button", { name: "Help", exact: true }).click();
    await page.getByRole("menuitem", { name: /Replay analyst tour/i }).click();
    await expect(page.locator(".driver-popover")).toBeVisible({ timeout: 5_000 });
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, "03_guided_tour.png") });
    await page.locator(".driver-popover-next-btn").click();
    await expect(page.locator(".driver-popover-title")).toContainText(/Test Lab/i);
    await page.locator(".driver-popover-close-btn").click();
    await page.getByRole("button", { name: /^Overview$/i }).click();
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "04_overview_dark.png"),
      fullPage: true,
    });
    await assertNoSeriousA11yViolations(page, "overview-dark");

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

    // 5. CSV batch upload via Monitor & Upload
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

    // 7. Investigations tab: status change, note edit & audit log verification
    await page.getByRole("button", { name: /^Investigations$/i }).click();
    const caseRow = page.locator("tr", { hasText: `E2E Case ${liveId}` }).first();
    await expect(caseRow).toBeVisible();
    const firstSelect = caseRow.locator("select[aria-label^='Status for investigation']");
    await firstSelect.selectOption("in_review");
    await expect(firstSelect).toHaveValue("in_review");
    await caseRow.getByRole("button", { name: "Edit" }).click();
    await caseRow.locator("textarea").fill(`Verified wash trade escalation ${suffix}`);
    await caseRow.getByRole("button", { name: "Save Notes" }).click();
    await expect(caseRow.getByText(`Verified wash trade escalation ${suffix}`)).toBeVisible();
    await expect(page.getByText("INVESTIGATION_UPDATED").first()).toBeVisible();
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "05_investigations.png"),
      fullPage: true,
    });
  });

  test("Test Lab downloads, CSV inspection/validation & Live Simulator SSE isolation + safe reset", async ({
    page,
  }) => {
    const suffix = Date.now().toString().slice(-6);
    await loginAs(page, "analyst", ANALYST_PASSWORD);

    // Record production count before test simulation
    const beforeOverviewText = await page.locator('[data-tour="overview-kpis"]').textContent();

    // 1. Test Lab schema toggle, download & isolated CSV inspection + error row test
    await page.getByRole("button", { name: /^Test Lab$/i }).click();
    await expect(page.getByText(/Downloadable Synthetic Test Datasets/i)).toBeVisible();
    await page.getByRole("button", { name: "View CSV Schema" }).click();
    await expect(page.getByText("CSV Column Schema & Data Dictionary")).toBeVisible();

    const downloadPromise = page.waitForEvent("download");
    await page.getByRole("button", { name: "Download CSV" }).first().click();
    const dl = await downloadPromise;
    expect(dl.suggestedFilename()).toContain(".csv");
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, "06_test_lab.png"), fullPage: true });
    await assertNoSeriousA11yViolations(page, "test-lab");

    const simCsv = [
      "external_trade_id,account_id,symbol,asset_class,side,quantity,price,reference_price,jurisdiction,trade_timestamp,velocity_1h,order_to_trade_ratio,counterparty_risk,self_trade_ratio",
      `SIM-TL-OK-${suffix},SIM-ACC-1,AAPL,EQUITY,BUY,40,220,220,US,2026-06-05T14:00:00Z,2,1.2,0.1,0.0`,
      `SIM-TL-BAD-${suffix},SIM-ACC-2,TSLA,EQUITY,BUY,-10,200,200,US,2026-06-05T14:01:00Z,1,1.0,0.1,0.0`,
    ].join("\n");

    await page.locator("#testlab-csv-input").setInputFiles({
      name: "sim_validation_pack.csv",
      mimeType: "text/csv",
      buffer: Buffer.from(simCsv, "utf-8"),
    });
    await expect(page.getByText(/Detected rows:\s*2/i)).toBeVisible();
    await page.getByLabel(/I confirm submitting this file/i).check();
    await page.getByRole("button", { name: "Confirm & Analyze CSV" }).click();
    await expect(page.getByText(/Accepted:\s*1/i)).toBeVisible();
    await expect(page.getByText(/Rejected:\s*1/i)).toBeVisible();

    // 2. Live Simulator SSE stream + inspection + isolation check + safe reset
    await page.getByRole("button", { name: /^Live Simulator$/i }).click();
    await page.getByLabel("Test Pattern Scenario").selectOption("structuring");
    await page.getByLabel("Injection Interval (ms)").selectOption("250");
    await page.getByLabel("Trade Volume (1-150)").fill("5");
    await page.getByRole("button", { name: "Start Simulation" }).click();

    await expect(page.getByText("COMPLETED")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByText("Processed", { exact: true })).toBeVisible();
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "07_live_simulator.png"),
      fullPage: true,
    });
    await assertNoSeriousA11yViolations(page, "live-simulator");

    // Verify simulated trade appears ONLY when Include simulated [SIM] trades is checked
    await page.getByRole("button", { name: /^Transactions$/i }).click();
    await page.getByLabel("Search ID / Account / Symbol").fill(`SIM-TL-OK-${suffix}`);
    await expect(page.getByText("No transactions match the selected filters.")).toBeVisible();
    await page.getByLabel(/Include simulated/i).check();
    await expect(page.getByRole("cell", { name: `SIM-TL-OK-${suffix}` })).toBeVisible();

    // Reset simulated data cleanly & verify production overview KPIs unaffected
    await page.getByRole("button", { name: /^Live Simulator$/i }).click();
    await page.getByRole("button", { name: "Reset Simulated Data" }).click();
    await expect(page.getByText(/Production records untouched/i)).toBeVisible();
    await page.getByRole("button", { name: /^Overview$/i }).click();
    const afterOverviewText = await page.locator('[data-tour="overview-kpis"]').textContent();
    expect(afterOverviewText).toEqual(beforeOverviewText);
  });

  test("RBAC matrix, Light Theme, Admin Console & Responsive Mobile/Tablet Accessibility", async ({
    page,
  }) => {
    // 1. Viewer read-only enforcement
    await loginAs(page, "viewer", VIEWER_PASSWORD);
    await expect(page.getByRole("button", { name: /Admin Console/i })).toHaveCount(0);
    await page.getByRole("button", { name: /Monitor & Upload/i }).click();
    await expect(page.getByText(/read-only permissions/i)).toBeVisible();
    await page.getByRole("button", { name: "Sign Out" }).click();
    await expect(page.getByText(/signed out cleanly/i)).toBeVisible();

    // 2. Admin login + Light Theme + Admin Console
    await loginAs(page, "admin", ADMIN_PASSWORD);
    await page.getByRole("button", { name: /Switch to light theme/i }).click();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
    await page.getByRole("button", { name: /Admin Console/i }).click();
    await expect(page.getByText(/User & Role Roster/i)).toBeVisible();
    await expect(page.getByText(/Active Security & Runtime Controls/i)).toBeVisible();
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "08_admin_light.png"),
      fullPage: true,
    });
    await assertNoSeriousA11yViolations(page, "admin-light");

    // 3. Tablet viewport (768x1024)
    await page.setViewportSize({ width: 768, height: 1024 });
    await page.getByRole("button", { name: "Open navigation menu" }).click();
    await page
      .getByRole("dialog", { name: "Mobile Navigation" })
      .getByRole("button", { name: /^Overview$/i })
      .click();
    await expect(page.getByText("Analyzed Trades")).toBeVisible();
    const tabletOverflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 2,
    );
    expect(tabletOverflow).toBe(false);

    // 4. Mobile phone viewport (390x844) + drawer + mobile transaction cards + touch targets
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "09_mobile_overview.png"),
      fullPage: true,
    });
    await page.getByRole("button", { name: "Open navigation menu" }).click();
    await page
      .getByRole("dialog", { name: "Mobile Navigation" })
      .getByRole("button", { name: /^Transactions$/i })
      .click();
    await expect(
      page.getByRole("heading", { name: "Transaction History", exact: true }),
    ).toBeVisible();
    await expect(page.locator(".mobile-cards-only .card-subtle").first()).toBeVisible();
    const firstInspectHeight = await page
      .locator(".mobile-cards-only .card-subtle button")
      .first()
      .evaluate((el) => el.getBoundingClientRect().height);
    expect(firstInspectHeight).toBeGreaterThanOrEqual(44);
    const mobileOverflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 2,
    );
    expect(mobileOverflow).toBe(false);
    await assertNoSeriousA11yViolations(page, "mobile-transactions");
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "10_mobile_transactions.png"),
      fullPage: true,
    });
  });
});
