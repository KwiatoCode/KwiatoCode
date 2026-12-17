import assert from "node:assert/strict";
import { setTimeout as delay } from "node:timers/promises";
import { chromium } from "../pdf/node_modules/playwright-core/index.mjs";
if (process.env.AGENTAI_ACCEPTANCE !== "1") throw Error("Isolated acceptance only");
const baseURL = "http://127.0.0.1:3000";
const forbidden = [];
async function eventually(check, label) {
  for (let n = 0; n < 150; n++) { if (await check()) return; await delay(100); }
  throw Error(label);
}
const browser = await chromium.launch({ headless: true });
try {
  const context = await browser.newContext({ baseURL, serviceWorkers: "block" });
  await context.route("**/*", (route) => {
    const request = route.request(), url = new URL(request.url());
    if (url.origin !== baseURL || request.method() !== "GET") {
      forbidden.push("outside read-only scope"); return route.abort();
    }
    if (url.pathname.startsWith("/api/") && !url.pathname.startsWith("/api/cke/sources")) {
      forbidden.push("unexpected API"); return route.abort();
    }
    if (url.pathname === "/zrodla-cke" || url.pathname.startsWith("/api/cke/sources") ||
      url.pathname.startsWith("/_next/static/") || url.pathname === "/favicon.ico") return route.continue();
    return route.abort(); // unrelated Next navigation prefetch
  });
  const page = await context.newPage();
  await page.goto("/zrodla-cke", { waitUntil: "domcontentloaded" });
  await eventually(async () => await page.locator("article").count() === 3, "Initial catalog missing");
  assert.equal(await page.getByRole("heading", { name: "Źródła CKE", exact: true }).count(), 1);
  const q = page.getByLabel("Szukaj w tytułach, opisach i tagach");
  const kind = page.getByLabel("Rodzaj dokumentu");
  const year = page.getByLabel("Rok dokumentu");
  async function submit(count) {
    await page.getByRole("button", { name: "Szukaj źródeł", exact: true }).click();
    await eventually(async () => (await page.getByRole("status").innerText()) === "Znaleziono dokumentów: " + count, "Wrong result count");
    assert.equal(await page.locator("article").count(), count);
  }
  await q.fill("ROZWIAZANIA"); await submit(1);
  assert.match(await page.locator("article").innerText(), /Zasady oceniania/);
  await page.getByRole("button", { name: "Pokaż historię wersji" }).click();
  await page.getByRole("heading", { name: "Historia wersji — 1" }).waitFor();
  await page.locator("article details summary").click();
  assert.match(await page.locator("article code").innerText(), /^[a-f0-9]{64}$/);
  for (const link of await page.locator("article a").all()) {
    assert.match(await link.getAttribute("href"), /^https:\/\/(cke\.gov\.pl|egzaminy\.gov\.pl)\//);
    assert.equal(await link.getAttribute("target"), "_blank");
    assert.match(await link.getAttribute("rel"), /noreferrer/);
  }
  await page.setViewportSize({ width: 390, height: 844 });
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), "Mobile page overflows");
  await page.setViewportSize({ width: 1280, height: 900 });
  await q.fill(""); await kind.selectOption("INFORMATOR"); await year.fill("2025"); await submit(1);
  assert.match(await page.locator("article").innerText(), /Informator/);
  await year.fill("2026"); await submit(0);
  await page.getByText("Brak źródeł dla tych filtrów.", { exact: false }).waitFor();
  await page.getByRole("button", { name: "Wyczyść filtry" }).click();
  await eventually(async () => await page.locator("article").count() === 3, "Reset failed");
  await page.reload({ waitUntil: "domcontentloaded" });
  await eventually(async () => await page.locator("article").count() === 3, "Reload failed");

  await page.route("**/api/cke/sources?*", (route) => route.fulfill({ status: 503, contentType: "application/json", body: "{}" }));
  await page.getByRole("button", { name: "Szukaj źródeł", exact: true }).click();
  await page.getByRole("button", { name: "Ponów odczyt katalogu" }).waitFor();
  assert.equal(await page.locator("article").count(), 0);
  assert.equal(await page.getByText("Brak źródeł dla tych filtrów.", { exact: false }).count(), 0);
  await page.unroute("**/api/cke/sources?*");
  await page.getByRole("button", { name: "Ponów odczyt katalogu" }).click();
  await eventually(async () => await page.locator("article").count() === 3, "Read recovery failed");
  assert.deepEqual(forbidden, []);
  await page.screenshot({ path: "/tmp/stage15-cke.png", fullPage: true });
  console.log("CKE BROWSER OK: actual API catalog, text/accents/type/year, empty filters, version history, source links, F5, mobile, 503/retry; no DB writes, AI or outbound requests.");
} finally { await browser.close(); }
