import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { loadStage5 } from "./load-stage5.mjs";
const { readEdition } = await loadStage5("src/lib/edition-validate.ts");
const { renderEdition } = await loadStage5("src/lib/editions/render.ts");
const student = JSON.parse(readFileSync("tests/fixtures/edition-student.json", "utf8"));
const teacher = JSON.parse(readFileSync("tests/fixtures/edition-teacher.json", "utf8"));
test("real Python projections pass the exact JS contracts", () => {
  assert.deepEqual(readEdition(student, student.id, "student"), student);
  assert.deepEqual(readEdition(teacher, teacher.id, "teacher"), teacher);
});
for (const [name, mutate] of [
  ["answer", (x) => { x.questions[0].answer = "SECRET"; }],
  ["seed", (x) => { x.seed = 2027; }],
  ["teacher title", (x) => { x.title = "Solution = ten"; }],
  ["wrong audience", (x) => { x.audience = "TEACHER"; }],
  ["wrong ID", (x) => { x.id = crypto.randomUUID(); }],
  ["extra report", (x) => { x.report = {}; }],
  ["wrong total", (x) => { x.total_points = 1; }],
  ["wrong sequence", (x) => { x.questions[0].number = 2; }],
  ["missing task", (x) => { x.questions = []; }],
]) test(`reject student payload: ${name}`, () => {
  const data = structuredClone(student); mutate(data);
  assert.throws(() => readEdition(data, student.id, "student"));
});
test("student HTML contains no solution, seed, hydration data, scripts, links or application API", () => {
  const html = renderEdition(student);
  assert.match(html, /lang="pl"/); assert.match(html, /Miejsce na obliczenia/);
  assert.doesNotMatch(html, /x = 10|solution_steps|scoring_rubric|content_hash|verification_spec|2027|<script|<a[ >]|__next|api\/materials/);
  assert.equal((html.match(/class="task"/g) || []).length, 5);
  assert.match(renderEdition(teacher), /x = 10/);
});
test("teacher free text is escaped, never interpreted as markup", () => {
  const data = structuredClone(teacher);
  data.title = '</title><script>alert("secret")</script>';
  data.questions[0].solution_steps = ['<img src=x onerror="alert(1)">'];
  const html = renderEdition(data);
  assert.doesNotMatch(html, /<script|<img/); assert.match(html, /&lt;script&gt;/);
});
test("two route handlers hard-code separate audiences; there is no page hydration", () => {
  for (const [path, audience] of [["uczen", "student"], ["nauczyciel", "teacher"]]) {
    const source = readFileSync(`src/app/materialy/[id]/${path}/route.ts`, "utf8");
    assert.match(source, new RegExp(`editionDocument\\(request, id, "${audience}"\\)`));
    assert.match(source, /force-dynamic/);
  }
});
