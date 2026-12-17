import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { loadStage5 } from "./load-stage5.mjs";
const { pdfMarkup } = await loadStage5("src/lib/editions/pdf-markup.ts");
const { printPdf } = await import("../pdf/print.mjs");
const student = JSON.parse(readFileSync("tests/fixtures/edition-student.json", "utf8"));
const teacher = JSON.parse(readFileSync("tests/fixtures/edition-teacher.json", "utf8"));
test("PDF markup preserves separate, escaped content and uses A4 print layout", () => {
  const html = pdfMarkup(student), other = pdfMarkup(teacher);
  assert.match(html, /@page\{size:A4/); assert.match(html, /break-inside:avoid-page/);
  assert.match(html, /· PDF<\/footer>/); assert.doesNotMatch(html, /Wersja HTML/);
  assert.doesNotMatch(html, /x = 10|solution_steps|content_hash|verification_spec|2027|<script|<a[ >]/);
  assert.match(other, /x = 10/); assert.equal((html.match(/class="task"/g) || []).length, 5);
});
test("teacher notes are escaped even in PDF source", () => {
  const data = structuredClone(teacher); data.title = '<img src="http://evil.test/">';
  const html = pdfMarkup(data); assert.doesNotMatch(html, /<img/); assert.match(html, /&lt;img/);
});
for (const input of [["http://evil.test", "student"], ["<!doctype html>", "admin"],
  ["x".repeat(512001), "student"], [null, "student"]]) {
  test("renderer refuses invalid input without starting Chromium: " + String(input[1]), async () => {
    await assert.rejects(printPdf(...input), /INVALID_PDF_INPUT/);
  });
}
test("CLI has fixed input and output; browser network, scripts and workers are blocked", () => {
  const browser = readFileSync("pdf/print.mjs", "utf8"), process = readFileSync("src/lib/server/pdf-process.ts", "utf8");
  assert.match(browser, /javaScriptEnabled: false/); assert.match(browser, /offline: true/);
  assert.match(browser, /route\.abort/); assert.match(browser, /serviceWorkers: "block"/);
  assert.doesNotMatch(browser, /page\.goto/); assert.match(process, /shell: false/);
  assert.match(process, /6000000/); assert.match(process, /35000/);
  assert.doesNotMatch(process, /\.\.\.process\.env|AGENTAI_INTERNAL_TOKEN/);
});
test("PDF routes hard-code audience; UI checks response before offering a file", () => {
  for (const [path, audience] of [["uczen", "student"], ["nauczyciel", "teacher"]]) {
    const source = readFileSync(`src/app/materialy/[id]/${path}/pdf/route.ts`, "utf8");
    assert.ok(source.includes(`pdfDocument(request, id, "${audience}")`));
    assert.match(source, /runtime = "nodejs"/);
  }
  const ui = readFileSync("src/components/materials/pdf-download.tsx", "utf8");
  assert.match(ui, /response\.ok/); assert.match(ui, /application\/pdf/);
  assert.match(ui, /%PDF-/); assert.match(ui, /aria-live="polite"/);
});
