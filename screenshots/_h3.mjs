import { chromium } from "playwright";
const BASE = "https://jumanak825-lang.github.io/spotnxt-signal";
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1440, height: 1000 } });
const reqs = new Map(), fails = [];
p.on("request", (r) => reqs.set(r.url(), (reqs.get(r.url()) || 0) + 1));
p.on("response", (r) => { if (r.status() >= 400) fails.push(r.status() + " " + r.url()); });
p.on("pageerror", (e) => fails.push("PAGEERROR " + String(e).slice(0, 300)));
await p.goto(BASE + "/simulator/", { waitUntil: "domcontentloaded" });
await p.waitForTimeout(8000);

console.log("=== most requested URLs ===");
[...reqs].sort((a, b2) => b2[1] - a[1]).slice(0, 6)
  .forEach(([u, n]) => console.log(`  ${String(n).padStart(3)}x  ${u.replace(BASE, "")}`));
console.log("\n=== failures (first 6) ===");
(fails.length ? fails.slice(0, 6) : ["none"]).forEach((f) => console.log("  " + f));
console.log("\nswitches on page:", await p.getByRole("switch").count());
console.log("skeletons:", await p.locator('[data-slot="skeleton"]').count());
await b.close();
