import fs from "node:fs";
import path from "node:path";
import { defineConfig } from "@playwright/test";

// Load gitignored root .env for local E2E runs without committing credentials
const rootEnvPath = path.resolve(process.cwd(), "..", ".env");
if (fs.existsSync(rootEnvPath)) {
  for (const line of fs.readFileSync(rootEnvPath, "utf-8").split(/\r?\n/)) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#") || !trimmed.includes("=")) continue;
    const eq = trimmed.indexOf("=");
    const key = trimmed.slice(0, eq).trim();
    const val = trimmed.slice(eq + 1).trim();
    if (key && !(key in process.env)) {
      process.env[key] = val;
    }
  }
}

export default defineConfig({
  testDir: "./e2e",
  timeout: 30_000,
  use: {
    baseURL: "http://127.0.0.1:6666",
    headless: true,
    viewport: { width: 1280, height: 800 },
    launchOptions: {
      args: ["--explicitly-allowed-ports=6666"],
    },
  },
  reporter: [["list"]],
});
