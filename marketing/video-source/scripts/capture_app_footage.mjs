import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { chromium } from "/home/shashank/system-designing/trade-investigation-platform/frontend/node_modules/@playwright/test/index.mjs";

const ROOT = path.resolve("/home/shashank/system-designing/trade-investigation-platform");
const VIDEO_SOURCE = path.join(ROOT, "marketing", "video-source");
const FOOTAGE_DIR = path.join(VIDEO_SOURCE, "public", "footage");
const TMP_RAW = path.join(VIDEO_SOURCE, ".tmp_capture");
fs.mkdirSync(FOOTAGE_DIR, { recursive: true });
fs.mkdirSync(TMP_RAW, { recursive: true });

// Read gitignored .env strictly in memory for local API auth (never printed/logged)
const envMap = {};
for (const line of fs.readFileSync(path.join(ROOT, ".env"), "utf-8").split(/\r?\n/)) {
  const s = line.trim();
  if (!s || s.startsWith("#") || !s.includes("=")) continue;
  const idx = s.indexOf("=");
  envMap[s.slice(0, idx).trim()] = s.slice(idx + 1).trim();
}

const loginRes = await fetch("http://127.0.0.1:6680/api/v1/auth/login", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ username: "analyst", password: envMap.BOOTSTRAP_ANALYST_PASSWORD }),
});
if (!loginRes.ok) {
  throw new Error(`Auth failed: ${loginRes.status}`);
}
const { access_token: token } = await loginRes.json();

// Ensure onboarding modal stays skipped cleanly during promo capture
await fetch("http://127.0.0.1:6680/api/v1/onboarding/status", {
  method: "PATCH",
  headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
  body: JSON.stringify({ status: "SKIPPED", checklist_dismissed: true }),
});

// Clean up any stale [SIM] records cleanly before capture
await fetch("http://127.0.0.1:6680/api/v1/simulator/reset", {
  method: "DELETE",
  headers: { Authorization: `Bearer ${token}` },
});

const browser = await chromium.launch({ headless: true });

async function newAuthedRecorder(name) {
  const recDir = path.join(TMP_RAW, name);
  fs.mkdirSync(recDir, { recursive: true });
  const ctx = await browser.newContext({
    viewport: { width: 1920, height: 1080 },
    recordVideo: { dir: recDir, size: { width: 1920, height: 1080 } },
  });
  await ctx.addInitScript((tok) => {
    sessionStorage.setItem("ts_access_token", tok);
    localStorage.setItem("ts_theme", "dark");
  }, token);
  const page = await ctx.newPage();
  return { ctx, page };
}

function transcodeClip(webmPath, outMp4Path, trimStartSec = 0.6) {
  execFileSync(
    "ffmpeg",
    [
      "-y",
      "-ss",
      String(trimStartSec),
      "-i",
      webmPath,
      "-vf",
      "fps=30,scale=1920:1080:flags=lanczos",
      "-c:v",
      "libx264",
      "-pix_fmt",
      "yuv420p",
      "-crf",
      "16",
      "-an",
      outMp4Path,
    ],
    { stdio: "inherit" }
  );
}

const suffix = Date.now().toString().slice(-6);
const simCsv = [
  "external_trade_id,account_id,symbol,asset_class,side,quantity,price,reference_price,jurisdiction,trade_timestamp,velocity_1h,order_to_trade_ratio,counterparty_risk,self_trade_ratio",
  `SYN-PROMO-01-${suffix},ACC-210,AAPL,EQUITY,BUY,45,225.1,224.8,US,2026-06-15T15:00:00Z,2,1.3,0.12,0.01`,
  `SYN-PROMO-02-${suffix},ACC-884,NVDA,EQUITY,SELL,8800,164.0,140.0,CAY,2026-06-15T02:15:00Z,31,26.0,0.91,0.68`,
  `SYN-PROMO-03-${suffix},ACC-412,MSFT,EQUITY,BUY,60,430.5,430.0,US,2026-06-15T14:20:00Z,3,1.5,0.14,0.02`,
  `SYN-PROMO-04-${suffix},ACC-909,BTC-USD,CRYPTO,SELL,18,110500.0,95000.0,BVI,2026-06-15T01:45:00Z,25,22.0,0.88,0.62`,
].join("\n");

// --- CLIP 1: Dashboard Overview + Test Lab Upload + AI Risk Detection ---
const rec1 = await newAuthedRecorder("clip1");
await rec1.page.goto("http://127.0.0.1:6680/");
await rec1.page.getByText("Analyzed Trades").waitFor({ state: "visible", timeout: 10000 });
await rec1.page.waitForTimeout(2600);

await rec1.page.getByRole("button", { name: /^Test Lab$/i }).click();
await rec1.page.getByText(/Downloadable Synthetic Test Datasets/i).waitFor({ state: "visible" });
await rec1.page.waitForTimeout(1000);

await rec1.page.locator("#testlab-csv-input").scrollIntoViewIfNeeded();
await rec1.page.locator("#testlab-csv-input").setInputFiles({
  name: "synthetic_surveillance_pack.csv",
  mimeType: "text/csv",
  buffer: Buffer.from(simCsv, "utf-8"),
});
await rec1.page.getByText(/Detected rows:\s*4/i).waitFor({ state: "visible" });
await rec1.page.waitForTimeout(1200);
await rec1.page.getByLabel(/I confirm submitting this file/i).check();
await rec1.page.getByRole("button", { name: "Confirm & Analyze CSV" }).click();
await rec1.page.getByText(/Batch Complete:/i).waitFor({ state: "visible", timeout: 10000 });
await rec1.page.locator("table").last().scrollIntoViewIfNeeded();
await rec1.page.waitForTimeout(2800);

const clip1Webm = await rec1.page.video().path();
await rec1.ctx.close();

// --- CLIP 2: Anomaly Detail Modal + Escalate + Investigation + Audit Trail ---
const rec2 = await newAuthedRecorder("clip2");
await rec2.page.goto("http://127.0.0.1:6680/");
await rec2.page.getByText("Analyzed Trades").waitFor({ state: "visible", timeout: 10000 });
await rec2.page.getByRole("button", { name: /^Transactions$/i }).click();
await rec2.page.getByLabel(/Include simulated/i).check();
await rec2.page.getByLabel("Search ID / Account / Symbol").fill(`SYN-PROMO-02-${suffix}`);
await rec2.page.getByRole("cell", { name: `SYN-PROMO-02-${suffix}` }).waitFor({ state: "visible" });
await rec2.page.waitForTimeout(1200);

await rec2.page.getByRole("button", { name: /^Inspect$/i }).first().click();
const dialog = rec2.page.getByRole("dialog");
await dialog.waitFor({ state: "visible" });
await rec2.page.waitForTimeout(2200);

await dialog.locator("#case-title").fill(`Wash Trade Escalation ${suffix}`);
await dialog.getByRole("button", { name: "Create Investigation" }).click();
await dialog.getByText("Investigation case opened.").waitFor({ state: "visible" });
await rec2.page.waitForTimeout(1000);
await dialog.getByRole("button", { name: "View in Investigations" }).click();
await rec2.page.getByText(`Wash Trade Escalation ${suffix}`, { exact: true }).waitFor({ state: "visible" });
await rec2.page.waitForTimeout(2800);

const clip2Webm = await rec2.page.video().path();
await rec2.ctx.close();
await browser.close();

// Transcode both raw webm files cleanly to lossless-like 1080p MP4 clips
transcodeClip(clip1Webm, path.join(FOOTAGE_DIR, "detection_flow.mp4"), 0.5);
transcodeClip(clip2Webm, path.join(FOOTAGE_DIR, "investigation_flow.mp4"), 0.8);

// Clean up simulated [SIM] promo records cleanly after recording
await fetch("http://127.0.0.1:6680/api/v1/simulator/reset", {
  method: "DELETE",
  headers: { Authorization: `Bearer ${token}` },
});
fs.rmSync(TMP_RAW, { recursive: true, force: true });
console.log("Captured 1080p MP4 clips cleanly into", FOOTAGE_DIR);
