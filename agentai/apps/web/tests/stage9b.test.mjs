import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { loadStage5 } from "./load-stage5.mjs";
const op = await loadStage5("src/lib/editor-operations.ts");
const { isMockWorksheet } = await loadStage5("src/lib/generator-validate.ts");
const { contentHash } = await loadStage5("src/lib/validation-hash.ts");
const material = JSON.parse(readFileSync("tests/fixtures/material.json", "utf8"));
const source = material.content.worksheet;
function frozen(x) { if (x && typeof x === "object") { Object.freeze(x); Object.values(x).forEach(frozen); } return x; }
frozen(source);
const id = source.questions[0].id;
test("copy has independent nested content and bounded title", () => {
  const copy = op.copyDraft(source, "x".repeat(150));
  assert.ok(copy.title.length <= 150); assert.match(copy.title, /kopia$/);
  copy.questions[0].answer = "x = 999";
  assert.notEqual(copy.questions[0].answer, source.questions[0].answer);
});
test("editing solution preserves equation identity and every other question", async () => {
  const result = op.editSolution(source, id, { answer: "x = 999", solution_steps: ["Sprawdź wynik."] });
  assert.equal(isMockWorksheet(result), true);
  assert.equal(result.questions[0].statement, source.questions[0].statement);
  assert.equal(result.questions[0].id, id);
  assert.deepEqual(result.questions.slice(1), source.questions.slice(1));
  assert.notEqual(await contentHash(result), await contentHash(source));
});
test("removal recomputes count, numbering, points and duration", () => {
  const result = op.removeQuestion(source, id);
  assert.equal(result.parameters.count, source.parameters.count - 1);
  assert.equal(result.questions[0].number, 1);
  assert.equal(result.total_points, source.total_points - source.questions[0].points);
  assert.equal(result.estimated_minutes, source.estimated_minutes - source.questions[0].estimated_minutes);
  assert.equal(isMockWorksheet(result), true);
});
test("last question cannot be removed", () => {
  const single = op.reviseQuestions(source, source.questions.slice(0, 1));
  assert.throws(() => op.removeQuestion(single, id));
});
test("invalid fields block saving without hiding typed values", () => {
  for (const answer of ["", " ", "x".repeat(81)])
    assert.equal(isMockWorksheet(op.editSolution(source, id, { answer, solution_steps: ["Krok"] })), false);
  for (const steps of [[], [""], Array(6).fill("Krok"), ["x".repeat(251)]])
    assert.equal(isMockWorksheet(op.editSolution(source, id, { answer: "x = 10", solution_steps: steps })), false);
});
test("candidate with duplicate identities is not a replacement", () => {
  assert.throws(() => op.replaceQuestion(source, id, source));
  assert.throws(() => op.replaceQuestion(source, "missing", source));
  assert.throws(() => op.replaceQuestion(source, id, { ...source, schema_version: "bad" }));
});
test("valid replacement changes only selected slot, never other edits", () => {
  const removed = op.removeQuestion(source, id);
  const edited = op.editSolution(removed, removed.questions[0].id, { answer: "x = 123", solution_steps: ["Błąd testowy"] });
  const target = edited.questions.at(-1).id;
  const replaced = op.replaceQuestion(edited, target, source);
  assert.equal(replaced.questions.at(-1).id, id);
  assert.deepEqual(replaced.questions.slice(0, -1), edited.questions.slice(0, -1));
  assert.equal(isMockWorksheet(replaced), true);
});
test("copy route exists; no mutation endpoint, automatic approval or HTML execution", () => {
  const editor = readFileSync("src/components/materials/material-editor.tsx", "utf8");
  const hook = readFileSync("src/components/materials/use-editor.ts", "utf8");
  assert.match(editor, /key=\{e.revision\}/);
  assert.match(editor, /!valid \|\| e.replacing \|\| e.validating/);
  assert.match(hook, /validation.clearValidation\(\)/);
  assert.match(hook, /if \(mounted.current\) apply/);
  assert.doesNotMatch(editor + hook, /dangerouslySetInnerHTML|method: "PATCH"|APPROVED/);
  assert.match(readFileSync("src/app/materialy/[id]/edytuj/page.tsx", "utf8"), /notFound\(\)/);
});
test("truncated copy title does not split an emoji surrogate pair", () => {
  const copy = op.copyDraft(source, 'a'.repeat(141) + '😀' + 'b'.repeat(10));
  assert.ok(copy.title.length <= 150);
  assert.doesNotMatch(copy.title, /[\uD800-\uDBFF](?![\uDC00-\uDFFF])/u);
});
test("custom title survives editor revisions and save remains manual", () => {
  const editor = readFileSync('src/components/materials/material-editor.tsx', 'utf8');
  const save = readFileSync('src/components/materials/save-material.tsx', 'utf8');
  assert.match(editor, /initialTitle=\{title\} onTitleChange=\{setTitle\}/);
  assert.match(save, /useState\(initialTitle \?\? worksheet.title\)/);
  assert.match(save, /onTitleChange\?\.\(event.target.value\)/);
  assert.match(editor, /Brak automatycznego zapisu/);
});
