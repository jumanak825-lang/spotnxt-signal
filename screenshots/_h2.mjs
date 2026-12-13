import { chromium } from "playwright";
const BASE = "https://jumanak825-lang.github.io/spotnxt-signal";
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1440, height: 1000 } });
const errs = [];
p.on("pageerror", (e) => errs.push("PAGEERROR: " + String(e).slice(0, 400)));
p.on("console", (m) => m.type() === "error" && errs.push("CONSOLE: " + m.text().slice(0, 400)));
await p.goto(BASE + "/simulator/", { waitUntil: "networkidle" });
await p.waitForTimeout(4000);

console.log("breadcrumb:", (await p.locator("header").innerText()).split("\n").slice(0,3).join(" / "));
console.log("active nav :", await p.locator('[data-active="true"]').first().innerText().catch(() => "NONE"));
console.log("selected   :", await p.locator("text=/of 11 selected/").innerText().catch(() => "NOT FOUND"));

const n = await p.getByRole("switch").count();
console.log("switches   :", n);
if (n) {
  const before = await p.locator("text=/of 11 selected/").innerText();
  await p.getByRole("switch").first().click();
  await p.waitForTimeout(700);
  const after = await p.locator("text=/of 11 selected/").innerText();
  console.log(`toggle     : "${before}" -> "${after}"  ${before !== after ? "HYDRATED" : "NOT HYDRATED"}`);
}
console.log("errors     :", errs.length ? errs.slice(0, 3) : "none");
await b.close();
