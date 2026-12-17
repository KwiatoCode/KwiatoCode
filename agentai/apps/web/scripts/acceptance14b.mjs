import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";
import { setTimeout as delay } from "node:timers/promises";
import { chromium } from "../pdf/node_modules/playwright-core/index.mjs";

if (process.env.AGENTAI_ACCEPTANCE !== "1") {
  throw new Error("Only the isolated acceptance stack may run this browser test.");
}
const baseURL = "http://127.0.0.1:3000";
const forbidden = [];
async function eventually(check, label) {
  const deadline = Date.now() + 15000;
  do {
    if (await check()) return;
    await delay(100);
  } while (Date.now() < deadline);
  throw new Error(label);
}
const browser = await chromium.launch({ headless: true });
try {
  const context = await browser.newContext({ baseURL });
  await context.route("**/*", async (route) => {
    const url = new URL(route.request().url());
    if (url.origin !== baseURL || url.pathname.startsWith("/api/ai/")) {
      forbidden.push(url.pathname);
      await route.abort();
    } else await route.continue();
  });
  async function api(path, data) {
    const response = data === undefined ? await context.request.get(path) :
      await context.request.post(path, { headers: { Origin: baseURL }, data });
    assert(response.ok(), `${path}: HTTP ${response.status()}`);
    return response.json();
  }
  const student = await api("/api/students", { request_id: randomUUID(),
    pseudonym: `E2E-14B-${randomUUID().slice(0, 8)}`, exam_year: 2027,
    target_percent: 60, lessons_per_week: 1, study_minutes_per_week: 60 });
  const plan = await api("/api/study-plans", { request_id: randomUUID(), student_id: student.id,
    start_date: "2026-10-01", weeks: 2, minutes_per_week: 60, confirmed: true });
  const progressPath = `/api/study-plans/${plan.id}/progress`;
  const studentProgress = () => api(`/api/students/${student.id}/progress`);
  const initialScores = await studentProgress();
  async function openPlan(page, reload = false) {
    if (reload) await page.reload({ waitUntil: "domcontentloaded" });
    else await page.goto(`/uczniowie/${student.id}/plan`, { waitUntil: "domcontentloaded" });
    const card = page.locator("details").filter({ hasText: plan.id }).first();
    await card.waitFor({ state: "visible" });
    if ((await card.getAttribute("open")) === null) await card.locator("summary").click();
    await card.getByRole("button", { name: "Odczytaj statusy sesji — bez AI", exact: true }).click();
    return card;
  }
  async function counts(card, done, skipped, planned) {
    const pattern = new RegExp(`Wykonane:\\s*${done}/6\\s*·\\s*pominięte:\\s*${skipped}\\s*·\\s*do zrobienia:\\s*${planned}`);
    await eventually(async () => pattern.test(await card.innerText()), `Wrong counts: ${done}/${skipped}/${planned}`);
  }
  async function action(page, card, name, status = 201) {
    const waiting = page.waitForResponse((r) => new URL(r.url()).pathname === progressPath && r.request().method() === "POST");
    await card.getByRole("button", { name, exact: true }).click();
    const response = await waiting;
    assert.equal(response.status(), status, name);
    return response;
  }
  const page = await context.newPage();
  let card = await openPlan(page);
  await counts(card, 0, 0, 6);
  await action(page, card, "Oznacz jako wykonaną — sesja 1");
  await counts(card, 1, 0, 5);
  await action(page, card, "Oznacz jako pominiętą — sesja 2");
  await counts(card, 1, 1, 4);
  card = await openPlan(page, true);
  await counts(card, 1, 1, 4);
  await action(page, card, "Przywróć do zrobienia — sesja 1");
  await counts(card, 0, 1, 5);
  const otherPage = await context.newPage();
  const staleCard = await openPlan(otherPage);
  await counts(staleCard, 0, 1, 5);
  await action(page, card, "Oznacz jako wykonaną — sesja 1");
  await counts(card, 1, 1, 4);
  await action(otherPage, staleCard, "Oznacz jako pominiętą — sesja 1", 409);
  await eventually(async () => /Stan lub ID zmienił się/.test(await staleCard.innerText()), "No conflict notice");
  card = await openPlan(page, true);
  await counts(card, 1, 1, 4);

  // Commit the request, then lose its response: retry must reuse the same ID.
  let lostRequest, committed;
  let drop = true;
  await page.route(`**${progressPath}`, async (route) => {
    if (drop && route.request().method() === "POST") {
      drop = false;
      lostRequest = route.request().postDataJSON();
      const response = await route.fetch();
      assert.equal(response.status(), 201);
      committed = await response.json();
      await route.abort("failed");
    } else await route.continue();
  });
  await card.getByRole("button", { name: "Oznacz jako wykonaną — sesja 3", exact: true }).click();
  const retry = card.getByRole("button", { name: "Sprawdź / ponów ten sam zapis", exact: true });
  await retry.waitFor({ state: "visible" });
  await eventually(async () => await retry.isEnabled(), "Retry did not become available");
  assert(await card.getByRole("button", { name: "Oznacz jako wykonaną — sesja 4", exact: true }).isDisabled());
  const retryResponse = page.waitForResponse((r) => new URL(r.url()).pathname === progressPath && r.request().method() === "POST");
  await retry.click();
  const response = await retryResponse;
  assert.equal(response.status(), 200);
  assert.deepEqual(response.request().postDataJSON(), lostRequest);
  const replay = await response.json();
  assert.equal(replay.revision, committed.revision);
  assert.equal(replay.recorded_at, committed.recorded_at);
  await counts(card, 2, 1, 3);
  await page.unroute(`**${progressPath}`);

  await page.route(`**${progressPath}`, (route) => route.fulfill({ status: 503, contentType: "application/json", body: '{}' }));
  await card.getByRole("button", { name: "Odśwież statusy sesji — bez AI", exact: true }).click();
  await eventually(async () => /Nie potwierdzono odczytu/.test(await card.innerText()), "No read error notice");
  assert(!/Wykonane:/.test(await card.innerText()), "A failed read invented counters");
  await page.unroute(`**${progressPath}`);
  await card.getByRole("button", { name: "Odczytaj statusy sesji — bez AI", exact: true }).click();
  await counts(card, 2, 1, 3);
  const stored = await api(`/api/study-plans?student_id=${student.id}`);
  assert.deepEqual(stored.items.find((item) => item.id === plan.id), plan);
  const finalScores = await studentProgress();
  for (const key of ["student", "skills", "assessments"]) assert.deepEqual(finalScores[key], initialScores[key]);
  assert.deepEqual(forbidden, []);
  console.log("BROWSER 14B OK: DONE/SKIPPED/reset, F5, two-tab 409, lost-response retry, failed read, unchanged plan/scores, no AI requests.");
} finally {
  await browser.close();
}
