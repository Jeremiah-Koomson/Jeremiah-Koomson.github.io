import { spawn } from "node:child_process";
import { setTimeout as delay } from "node:timers/promises";
import { chromium } from "playwright";
import { readFile, stat } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const port = 4173;
const base = `http://127.0.0.1:${port}`;
const server = spawn("python3", ["-m", "http.server", String(port), "--bind", "127.0.0.1"], {
  cwd: root, stdio: "ignore",
});
let browser;

async function waitForServer() {
  for (let attempt = 0; attempt < 40; attempt += 1) {
    try {
      const response = await fetch(base);
      if (response.ok) return;
    } catch {}
    await delay(250);
  }
  throw new Error("Local test server did not start.");
}

try {
  await waitForServer();
  browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
  const pageErrors = [];
  page.on("pageerror", error => pageErrors.push(error.message));

  const home = await page.goto(base, { waitUntil: "networkidle" });
  if (!home?.ok()) throw new Error(`Homepage returned HTTP ${home?.status()}`);
  if (await page.title() !== "Jeremiah Koomson | Computer Science & Cybersecurity") throw new Error("Homepage title mismatch.");

  const menu = page.locator(".menu-toggle");
  const nav = page.locator("#primary-nav");
  await menu.click();
  if (await menu.getAttribute("aria-expanded") !== "true") throw new Error("Mobile navigation did not open.");
  await page.keyboard.press("Escape");
  if (await menu.getAttribute("aria-expanded") !== "false") throw new Error("Escape did not close mobile navigation.");

  await page.goto(`${base}/projects/jehsl.html`, { waitUntil: "networkidle" });
  if (!((await page.title()).includes("JEHSL"))) throw new Error("JEHSL page title mismatch.");
  if (!(await page.getByText("not a production SOC", { exact: false }).count())) {
    throw new Error("JEHSL scope disclaimer is missing.");
  }

  const cvPath = path.join(root, "assets/docs/Jeremiah_Koomson_CV.pdf");
  const cvStats = await stat(cvPath);
  const cvBytes = await readFile(cvPath);
  if (cvStats.size < 1000 || cvBytes.subarray(0, 5).toString() !== "%PDF-") {
    throw new Error("CV PDF is missing, unexpectedly small, or has an invalid PDF signature.");
  }

  if (pageErrors.length) throw new Error(`Browser JavaScript errors: ${pageErrors.join("; ")}`);
  console.log("Browser smoke tests passed: homepage, mobile menu, JEHSL page, and CV PDF.");
} finally {
  if (browser) await browser.close();
  server.kill("SIGTERM");
}
