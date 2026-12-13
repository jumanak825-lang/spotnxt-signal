import { chromium } from "playwright";
const BASE = "https://jumanak825-lang.github.io/spotnxt-signal";
const b = await chromium.launch();
for (const path of ["/actions/", "/creative/", "/architecture/"]) {
  const p = await b.newPage({ viewport: { width: 1440, height: 1000 } });
  const bad = [];
  p.on("response", (r) => { if (r.status() >= 400) bad.push(r.status() + " " + r.url()); });
  p.on("pageerror", (e) => bad.push("PAGEERROR " + String(e).slice(0, 200)));
  await p.goto(BASE + path, { waitUntil: "networkidle" });
  await p.waitForTimeout(2500);
  const svgs = await p.locator("svg.recharts-surface").count();
  const skel = await p.locator('[data-slot="skeleton"]').count();
  console.log(`\n${path}  charts=${svgs} skeletons=${skel}`);
  bad.slice(0, 6).forEach((u) => console.log("   " + u));
  if (!bad.length) console.log("   no failed responses");
  await p.close();
}
await b.close();
