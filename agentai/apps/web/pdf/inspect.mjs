import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
// PDF extraction uses mathematical italic Unicode and the typographic minus.
const compact = (text) => text.normalize("NFKC").replace(/−/g, "-").replace(/\s+/g, " ").replace(/\(\s+/g, "(").replace(/\s+\)/g, ")").trim();
export function inspectPdf(data, edition) {
  const options = { input: Buffer.from(data), encoding: "utf8", maxBuffer: 2000000, timeout: 15000 };
  const info = execFileSync("pdfinfo", ["-"], options);
  const text = execFileSync("pdftotext", ["-layout", "-", "-"], options);
  assert.match(info, /Page size:\s+59[45]\.[0-9]+ x 84[12]\.[0-9]+ pts \(A4\)/);
  const count = Number(info.match(/Pages:\s+(\d+)/)?.[1]);
  const pages = text.split("\f").filter((page) => page.trim()).map(compact);
  assert.equal(pages.length, count); assert.ok(count >= 1 && count <= 12);
  pages.forEach((page, index) => {
    assert.ok(page.includes(`Strona ${index + 1} z ${count}`), "Missing page number");
    assert.match(page, /Zadanie \d+/, "Empty page or orphaned header/footer");
  });
  assert.ok(compact(text).includes(compact(edition.title)), "Missing title or Polish glyphs");
  for (const question of edition.questions) {
    const page = pages.find((content) => new RegExp(`Zadanie ${question.number}[^0-9]`).test(content));
    assert.ok(page && page.includes(compact(question.statement)), "Task split or missing");
    if (edition.audience === "TEACHER") {
      assert.ok(page.includes(compact(question.answer)), "Missing answer");
      assert.ok(page.includes(compact(question.solution_steps.at(-1))), "Solution split across pages");
      assert.ok(page.includes(compact(question.scoring_rubric.at(-1).criterion)), "Rubric split");
    }
  }
  if (edition.audience === "STUDENT") {
    assert.doesNotMatch(compact(text + info), /x = 10|solution_steps|verification_spec|content_hash|TEST-E|2027/);
    assert.match(text, /pseudonim/);
  }
  assert.doesNotMatch(text + info, /localhost|127\.0\.0\.1|file:\/\/|about:blank|Wersja HTML|\uFFFD/);
  return { pages: count, text };
}
