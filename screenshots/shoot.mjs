/**
 * Screenshots every page at desktop and phone width, and fails loudly on a
 * console error or a horizontal overflow. Run with the dev server up:
 *   node screenshots/shoot.mjs [baseUrl]
 */
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const OUT = dirname(fileURLToPath(import.meta.url));
const BASE = process.argv[2] ?? "http://localhost:3000";
const PAGES = [
  ["overview", "/"],
  ["actions", "/actions"],
  ["creative", "/creative"],
  ["competitors", "/competitors"],
  ["simulator", "/simulator"],
  ["ledger", "/ledger"],
  ["architecture", "/architecture"],
];
const VIEWPORTS = [
  ["desktop", 1440, 1000],
  ["phone", 390, 844],
  ["narrow", 500, 900],
];

for (const [vpName] of VIEWPORTS) mkdirSync(join(OUT, vpName), { recursive: true });

const browser = await chromium.launch();
let problems = 0;

for (const [vpName, width, height] of VIEWPORTS) {
  const context = await browser.newContext({
    viewport: { width, height },
    deviceScaleFactor: 2,
  });
  for (const [name, path] of PAGES) {
    const page = await context.newPage();
    const errors = [];
    page.on("console", (m) => {
      if (m.type() === "error") errors.push(m.text());
    });
    page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));

    const res = await page.goto(BASE + path, { waitUntil: "networkidle", timeout: 60000 });
    if (!res || res.status() >= 400) {
      console.log(`FAIL ${vpName}/${name}: HTTP ${res?.status()}`);
      problems++;
      await page.close();
      continue;
    }
    await page.waitForTimeout(900);

    const overflow = await page.evaluate(() => {
      const d = document.documentElement;
      return { scrollW: d.scrollWidth, clientW: d.clientWidth };
    });
    const overflows = overflow.scrollW > overflow.clientW + 1;

    await page.screenshot({
      path: join(OUT, vpName, `${name}.png`),
      fullPage: true,
    });

    const flags = [];
    if (overflows) flags.push(`H-OVERFLOW ${overflow.scrollW}>${overflow.clientW}`);
    if (errors.length) flags.push(`CONSOLE: ${errors.slice(0, 2).join(" | ")}`);
    if (flags.length) problems++;
    console.log(
      `${flags.length ? "FAIL" : "ok  "} ${vpName}/${name}${flags.length ? "  " + flags.join("  ") : ""}`,
    );
    await page.close();
  }
  await context.close();
}

await browser.close();
console.log(problems ? `\n${problems} page(s) need attention` : "\nall pages clean");
process.exit(problems ? 1 : 0);
