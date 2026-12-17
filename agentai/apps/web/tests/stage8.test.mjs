import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { loadStage5 } from "./load-stage5.mjs";
const { isMathReport } = await loadStage5("src/lib/validation-validate.ts");
const { contentHash } = await loadStage5("src/lib/validation-hash.ts");
const worksheet = JSON.parse(readFileSync("tests/fixtures/mock-preview.json", "utf8"));
const report = JSON.parse(readFileSync("tests/fixtures/math-report.json", "utf8"));

test("Python and JS hashes agree and a valid report stays unapproved", async () => {
  assert.equal(await contentHash(worksheet), report.worksheet_hash);
  assert.equal(await isMathReport(report, worksheet), true);
  assert.equal(report.approval_status, "UNAPPROVED");
  const reordered = Object.fromEntries(Object.entries(worksheet).reverse());
  assert.equal(await contentHash(reordered), report.worksheet_hash);
});
for (const [label, mutate] of [
  ["false approval", (r) => { r.approval_status = "APPROVED"; }],
  ["fake version", (r) => { r.validator_version = "fake"; }],
  ["fake schema", (r) => { r.schema_version = "new"; }],
  ["forged aggregate", (r) => { r.status = "REJECTED"; }],
  ["wrong worksheet hash", (r) => { r.worksheet_hash = "0".repeat(64); }],
  ["wrong question hash", (r) => { r.results[0].content_hash = "0".repeat(64); }],
  ["wrong question id", (r) => { r.results[0].question_id = r.results[1].question_id; }],
  ["missing result", (r) => { r.results.pop(); }],
  ["extra result", (r) => { r.results.push(r.results[0]); }],
  ["reordered results", (r) => { r.results.reverse(); }],
  ["wrong number", (r) => { r.results[0].number = 2; }],
  ["missing check", (r) => { r.results[0].checks.pop(); }],
  ["reordered checks", (r) => { r.results[0].checks.reverse(); }],
  ["unknown check", (r) => { r.results[0].checks[0].code = "AI_SAYS_OK"; }],
  ["failure labelled verified", (r) => { r.results[0].checks[0].status = "FAILED"; }],
  ["unsupported labelled verified", (r) => { r.results[0].checks[0].status = "UNSUPPORTED"; }],
  ["blank answer", (r) => { r.results[0].computed_answer = " "; }],
  ["unexpected metadata", (r) => { r.secret = "x"; }],
]) {
  test(`report rejected: ${label}`, async () => {
    const changed = structuredClone(report); mutate(changed);
    assert.equal(await isMathReport(changed, worksheet), false);
  });
}
test("stale report is rejected even with unchanged equation identity", async () => {
  for (const field of ["answer", "solution_steps", "scoring_rubric"]) {
    const changed = structuredClone(worksheet);
    if (field === "answer") changed.questions[0].answer = "x = 11";
    if (field === "solution_steps") changed.questions[0].solution_steps[0] = "Inna metoda.";
    if (field === "scoring_rubric") changed.questions[0].scoring_rubric[0].criterion = "Inne kryterium.";
    assert.equal(await isMathReport(report, changed), false);
  }
});
test("UI displays separate verification and approval states and ignores stale replies", () => {
  const hook = readFileSync("src/components/generator/use-validation.ts", "utf8");
  assert.match(hook, /current === epoch.current/);
  const summary = readFileSync("src/components/generator/validation-summary.tsx", "utf8");
  assert.match(summary, /nadal wymaga Twojego zatwierdzenia/);
  assert.doesNotMatch(summary, /dangerouslySetInnerHTML/);
});
