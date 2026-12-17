import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { loadStage5 } from "../tests/load-stage5.mjs";
import { inspectPdf } from "../pdf/inspect.mjs";
const { renderPdf, PdfBusyError } = await loadStage5("src/lib/server/pdf-process.ts");
const { pdfMarkup } = await loadStage5("src/lib/editions/pdf-markup.ts");
const { readEdition } = await loadStage5("src/lib/edition-validate.ts");

for (const audience of ["student", "teacher"]) {
  const original = JSON.parse(readFileSync(`tests/fixtures/edition-${audience}.json`, "utf8"));
  for (const count of [5, 10]) {
    const fixture = structuredClone(original);
    if (count === 10) {
      fixture.questions = [...fixture.questions, ...structuredClone(fixture.questions)];
      fixture.questions.forEach((q, index) => { q.number = index + 1; });
      fixture.total_points *= 2;
    }
    const edition = readEdition(fixture, fixture.id, audience);
    const first = renderPdf(pdfMarkup(edition), audience);
    await assert.rejects(renderPdf(pdfMarkup(edition), audience), PdfBusyError);
    const result = inspectPdf(await first, edition);
    console.log(`PDF RENDER OK: ${audience}, ${count} tasks, ${result.pages} A4 pages, glyphs and page numbering.`);
  }
}
console.log("PDF CONTENT OK: separate data, no teacher answers in student PDF; no task splits in these fixtures.");
