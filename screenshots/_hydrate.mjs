import { chromium } from "playwright";
const BASE = "https://jumanak825-lang.github.io/spotnxt-signal";
const b = await chromium.launch();

// 1. Is the simulator interactive at all?
let p = await b.newPage({ viewport: { width: 1440, height: 1000 } });
const errs = [];
p.on("pageerror", (e) => errs.push(String(e).slice(0, 300)));
p.on("console", (m) => m.type() === "error" && errs.push("CONSOLE " + m.text().slice(0, 300)));
await p.goto(BASE + "/simulator/", { waitUntil: "networkidle" });
await p.waitForTimeout(3000);
const before = await p.locator("text=Monthly impact").locator("..").locator("p").nth(1).innerText();
await p.getByRole("button", { name: "Select all" }).click().catch((e) => errs.push("CLICK FAILED " + e.message.slice(0,120)));
await p.waitForTimeout(800);
const after = await p.locator("text=Monthly impact").locator("..").locator("p").nth(1).innerText();
console.log(`simulator: "${before}" -> "${after}"  ${before !== after ? "INTERACTIVE" : "DEAD"}`);
await p.close();

// 2. Does the SHAP chart ever appear?
p = await b.newPage({ viewport: { width: 1440, height: 1000 } });
p.on("pageerror", (e) => errs.push("CREATIVE " + String(e).slice(0, 300)));
p.on("console", (m) => m.type() === "error" && errs.push("CREATIVE CONSOLE " + m.text().slice(0, 300)));
await p.goto(BASE + "/creative/", { waitUntil: "networkidle" });
for (const t of [1000, 3000, 6000]) {
  await p.waitForTimeout(t === 1000 ? 1000 : 2000);
  console.log(`  creative @${t}ms: charts=${await p.locator("svg.recharts-surface").count()} skeletons=${await p.locator('[data-slot="skeleton"]').count()}`);
}
console.log("  filter buttons work:", await (async () => {
  const b4 = await p.locator("tbody tr").count();
  await p.getByRole("radio", { name: /fatigued/i }).click().catch(() => {});
  await p.waitForTimeout(600);
  const af = await p.locator("tbody tr").count();
  return `${b4} rows -> ${af} rows ${b4 !== af ? "INTERACTIVE" : "DEAD"}`;
})());
await p.close();
await b.close();
console.log("\nerrors:", errs.length ? errs.slice(0, 4) : "none");
