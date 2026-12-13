import { chromium } from "playwright";
const BASE = "https://jumanak825-lang.github.io/spotnxt-signal";
const PAGES = [["overview","/"],["actions","/actions/"],["creative","/creative/"],
  ["competitors","/competitors/"],["simulator","/simulator/"],["ledger","/ledger/"],
  ["architecture","/architecture/"]];
const b = await chromium.launch();
let bad = 0;
for (const [name, path] of PAGES) {
  const p = await b.newPage({ viewport: { width: 1440, height: 1000 } });
  const errs = [];
  p.on("console", (m) => m.type() === "error" && errs.push(m.text()));
  p.on("pageerror", (e) => errs.push(String(e)));
  p.on("requestfailed", (r) => errs.push("failed: " + r.url()));
  await p.goto(BASE + path, { waitUntil: "networkidle" });
  await p.waitForTimeout(1200);
  const svgs = await p.locator("svg.recharts-surface").count();
  const overflow = await p.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
  const h1 = await p.locator("h1").first().innerText().catch(() => "NO H1");
  const ok = errs.length === 0 && !overflow && h1 !== "NO H1";
  if (!ok) bad++;
  console.log(`${ok ? "ok  " : "FAIL"} ${name.padEnd(13)} h1="${h1}" charts=${svgs} overflow=${overflow} errors=${errs.length ? errs.slice(0,2).join(" | ") : "none"}`);
  if (name === "actions") await p.screenshot({ path: "screenshots/_live_actions.png" });
  await p.close();
}
await b.close();
console.log(bad ? `\n${bad} page(s) need attention` : "\nlive site: all pages clean");
