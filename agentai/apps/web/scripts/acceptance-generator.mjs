import assert from "node:assert/strict";
import { readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { chromium } from "../pdf/node_modules/playwright-core/index.mjs";

if (process.env.AGENTAI_ACCEPTANCE !== "1") throw Error("Isolated acceptance only");
const base = "https://tutor.example.test";
const output = process.env.AGENTAI_REPORT_DIR;
if (output && output !== "/out") throw Error("Only the isolated /out report mount is allowed");
const browser = await chromium.launch({ headless: true, args: ["--no-sandbox"] });
const errors = [], forbidden = [];
let page;
try {
  const context = await browser.newContext({ baseURL: base, ignoreHTTPSErrors: true, acceptDownloads: true }); // Private CA of the disposable acceptance stack only.
  await context.route("**/*", async route => {
    const url = new URL(route.request().url());
    if (url.origin !== base || url.pathname.startsWith("/api/ai/")) { forbidden.push(url.pathname); await route.abort(); }
    else await route.continue();
  });
  page = await context.newPage();
  page.on("pageerror", error => errors.push(error.message));
  await page.goto("/logowanie");
  await page.getByLabel("Login", { exact: true }).fill("teacher");
  await page.getByLabel("Hasło", { exact: true }).fill("acceptance-password-ONLY");
  await page.getByRole("button", { name: "Zaloguj", exact: true }).click();
  await page.waitForURL(base + "/");
  await page.goto("/generator");
  const thematicCatalogue = page.waitForResponse(response => response.url() === base + "/api/generation/catalogue");
  await page.getByLabel("Tryb generatora", { exact: true }).selectOption("curriculum");
  assert.equal((await thematicCatalogue).status(), 200);
  const catalogueResponse = await context.request.get(base + "/api/generation/catalogue");
  assert.equal(catalogueResponse.status(), 200);
  const catalogue = await catalogueResponse.json();
  assert.equal(catalogue.areas.length, 13);
  assert(catalogue.skills.length >= 29);
  const first = catalogue.skills.find(skill => skill.max_count >= 3);
  assert(first);
  await page.getByRole("group", { name: "Tematy zadań" }).getByRole("checkbox").first().waitFor();
  await page.getByLabel("Szukaj tematu", { exact: true }).fill(first.title);
  await page.getByRole("group", { name: "Tematy zadań" }).getByRole("checkbox").first().check();
  await page.getByLabel("Liczba zadań", { exact: true }).fill("3");
  await page.getByLabel("Numer zestawu (seed)", { exact: true }).fill("501234");
  let previewWait = page.waitForResponse(response => response.url() === base + "/api/generation/preview" && response.request().method() === "POST");
  await page.getByRole("button", { name: "Generuj zestaw", exact: true }).click();
  let previewResponse = await previewWait;
  assert.equal(previewResponse.status(), 200);
  const single = await previewResponse.json();
  assert.equal(single.questions.length, 3);
  assert(single.questions.every(q => q.verification_spec.skill === first.id));
  await page.getByText("3/3 zadań sprawdzonych matematycznie", { exact: true }).waitFor();
  assert.equal(await page.getByRole("link", { name: "Pobierz DOCX ucznia", exact: true }).count(), 0);
  const repeat = await context.request.post(base + "/api/generation/preview", { headers: { Origin: base }, data: single.parameters });
  assert.equal(repeat.status(), 200); assert.deepEqual(await repeat.json(), single);
  await page.getByRole("button", { name: "Wyczyść wybór", exact: true }).click();
  await page.getByLabel("Szukaj tematu", { exact: true }).fill("");
  await page.getByLabel("Dział", { exact: true }).selectOption(catalogue.areas[0].id);
  const filteredCount = await page.getByRole("group", { name: "Tematy zadań" }).getByRole("checkbox").count();
  assert.equal(filteredCount, catalogue.skills.filter(skill => skill.area_id === catalogue.areas[0].id).length);
  await page.getByRole("button", { name: "Zaznacz widoczne", exact: true }).click();
  await page.getByLabel("Dział", { exact: true }).selectOption("all");
  await page.getByRole("button", { name: "Zaznacz widoczne", exact: true }).click();
  await page.getByLabel("Liczba zadań", { exact: true }).fill("30");
  await page.getByLabel("Numer zestawu (seed)", { exact: true }).fill("502345");
  if (output) await page.screenshot({ path: join(output, "generator-form.png"), fullPage: true });
  previewWait = page.waitForResponse(response => response.url() === base + "/api/generation/preview" && response.request().method() === "POST");
  await page.getByRole("button", { name: "Generuj zestaw", exact: true }).click();
  previewResponse = await previewWait;
  assert.equal(previewResponse.status(), 200);
  const mixed = await previewResponse.json();
  assert.equal(mixed.questions.length, 30);
  const areas = new Set(mixed.questions.map(q => catalogue.skills.find(skill => skill.id === q.verification_spec.skill)?.area_id));
  assert.equal(areas.size, 13);
  await page.getByText("30/30 zadań sprawdzonych matematycznie", { exact: true }).waitFor();
  await page.getByText("Szacowany czas zadań przekracza plan. Zmniejsz liczbę zadań lub zwiększ czas.", { exact: true }).waitFor();
  const privateTitle = "Notatka nauczyciela ACCEPTANCE-PRIVATE-METADATA";
  await page.getByLabel("Tytuł materiału", { exact: true }).fill(privateTitle);
  await page.getByRole("button", { name: "Zapisz szkic w Materiałach", exact: true }).click();
  const link = page.getByRole("link", { name: "Otwórz zapisany szkic", exact: true });
  await link.waitFor(); const path = await link.getAttribute("href");
  assert.match(path, /^\/materialy\/[a-f0-9-]{36}$/);
  await link.click();
  await page.getByRole("heading", { name: "Zatwierdź zapisany materiał", exact: true }).waitFor();
  assert.equal((await context.request.get(base + path + "/uczen")).status(), 409);
  await page.getByRole("checkbox", { name: "Przejrzałem zadania, odpowiedzi i punktację. Zatwierdzam ten materiał.", exact: true }).check();
  await page.getByRole("button", { name: "Zatwierdź materiał", exact: true }).click();
  await page.getByRole("heading", { name: "Materiał zatwierdzony", exact: true }).waitFor();
  if (output) await page.screenshot({ path: join(output, "generator-approved.png"), fullPage: true });
  for (const [audience, label] of [["uczen", "ucznia"], ["nauczyciel", "nauczyciela"]]) {
    const htmlResponse = await context.request.get(base + path + "/" + audience);
    assert.equal(htmlResponse.status(), 200);
    const html = await htmlResponse.text();
    assert.equal((html.match(/class="task"/g) || []).length, 30);
    assert.doesNotMatch(html, /verification_spec|worksheet_hash|solution_steps|source_refs/);
    if (audience === "uczen") {
      assert.doesNotMatch(html, /ACCEPTANCE-PRIVATE-METADATA|class="answer"|class="rubric"|class="steps"/);
      assert.match(html, /Matematyka — karta pracy/);
    } else { assert.match(html, /ACCEPTANCE-PRIVATE-METADATA|class="answer"/); }
    for (const kind of ["HTML", "DOCX"]) {
      const waiting = page.waitForEvent("download");
      await page.getByRole("link", { name: `Pobierz ${kind} ${label}`, exact: true }).click();
      const download = await waiting;
      assert.equal(await download.failure(), null);
      const data = await readFile(await download.path());
      assert(data.length > 1000);
      if (kind === "DOCX") assert.equal(data.readUInt32LE(0), 0x04034b50);
      if (audience === "uczen") assert.doesNotMatch(data.toString("utf8"), /ACCEPTANCE-PRIVATE-METADATA|Propozycja punktacji/);
      if (output) await download.saveAs(join(output, `generator-${audience}.${kind.toLowerCase()}`));
    }
    const waiting = page.waitForEvent("download", { timeout: 60000 });
    await page.getByRole("button", { name: `Pobierz PDF ${label}`, exact: true }).click();
    const download = await waiting; assert.equal(await download.failure(), null);
    const data = await readFile(await download.path());
    assert.equal(data.subarray(0, 5).toString("ascii"), "%PDF-");
    assert(data.length > 1000 && data.length <= 6000000);
    if (output) await download.saveAs(join(output, `generator-${audience}.pdf`));
  }
  await page.reload();
  await page.getByRole("heading", { name: "Materiał zatwierdzony", exact: true }).waitFor();
  await page.getByRole("link", { name: "Pobierz DOCX ucznia", exact: true }).waitFor();
  assert.deepEqual(errors, []); assert.deepEqual(forbidden, []);
  console.log("GENERATOR BROWSER PASS: topic search and area filter, single/mixed 30 tasks over 13 areas, reproducible seed, VERIFIED separate from approval, persistent save/approval, student/teacher HTML/PDF/DOCX downloads, no AI or external requests.");
} catch (error) {
  if (output && page) {
    try {
      await page.screenshot({ path: join(output, "generator-failure.png"), fullPage: true });
      await writeFile(join(output, "generator-failure.json"), JSON.stringify({
        status: "FAIL", path: new URL(page.url()).pathname,
        error_type: error instanceof Error ? error.name : "UnknownError",
      }, null, 2), "utf8");
    } catch { console.error("GENERATOR: failure screenshot could not be saved."); }
  }
  console.error("GENERATOR BROWSER FAIL: isolated acceptance did not complete.");
  throw error;
} finally { await browser.close(); }
