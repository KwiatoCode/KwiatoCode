import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { loadStage5 } from "./load-stage5.mjs";

const { isQuestion } = await loadStage5("src/lib/question-validate.ts");
const { isMockWorksheet } = await loadStage5("src/lib/generator-validate.ts");
const sample = JSON.parse(readFileSync("tests/fixtures/mock-preview.json", "utf8"));
test("shared Question v1 is used by the live preview", () => {
  assert.equal(isMockWorksheet(sample), true);
  assert.equal(isQuestion(sample.questions[0]), true);
  assert.equal(sample.questions[0].id, "60c67ff3-e84c-5d5d-9198-6657a244b580");
});
for (const [path, value] of [
  [["schema_version"], "other"], [["id"], "broken"], [["number"], true],
  [["difficulty"], "P0"], [["skill_ids"], ["CKE.fake"]], [["answer_type"], "CODE"],
  [["statement"], "unrelated text"], [["answer"], " "], [["solution_steps"], [" "]],
  [["solution_steps"], ["x".repeat(251)]], [["scoring_rubric"], [{ criterion: "Test", points: 1 }]],
  [["verification_spec", "a"], true], [["verification_spec", "a"], "3"],
  [["verification_spec", "a"], 0], [["verification_spec", "b"], 0],
  [["verification_spec", "c"], 34], [["verification_spec", "domain"], "INTEGER"],
  [["verification_spec", "code"], "eval"], [["assumptions"], []],
  [["source_kind"], "OFFICIAL"], [["source_refs"], ["https://example.com"]],
  [["validator_status"], "VERIFIED"], [["validator_version"], "fake"],
  [["review_reason"], "VALIDATED"], [["secret"], "hidden"],
]) {
  test(`Question rejected: ${path.join(".")}=${JSON.stringify(value)}`, () => {
    const changed = structuredClone(sample);
    let target = changed.questions[0];
    for (const key of path.slice(0, -1)) target = target[key];
    target[path.at(-1)] = value;
    assert.equal(isQuestion(changed.questions[0]), false);
    assert.equal(isMockWorksheet(changed), false);
  });
}
test("no field is optional and schema checks never assert correct mathematics", () => {
  for (const key of Object.keys(sample.questions[0])) {
    const changed = structuredClone(sample.questions[0]); delete changed[key];
    assert.equal(isQuestion(changed), false, key);
  }
  const changed = structuredClone(sample.questions[0]); changed.answer = "x = 999";
  assert.equal(isQuestion(changed), true); // Structural check, NOT a solver.
  assert.equal(changed.validator_status, "REQUIRES_REVIEW");
});
test("worksheet refuses an old version and duplicated identities", () => {
  assert.equal(isMockWorksheet({ ...sample, schema_version: "mock-v1" }), false);
  const changed = structuredClone(sample); changed.questions[1].id = changed.questions[0].id;
  assert.equal(isMockWorksheet(changed), false);
});
test("teacher metadata does not claim approval, persistence or CKE mapping", () => {
  const component = readFileSync("src/components/generator/question-details.tsx", "utf8");
  assert.match(component, /Poprawny format nie potwierdza poprawności/);
  assert.match(component, /bez mapowania do CKE/);
  assert.doesNotMatch(component, /dangerouslySetInnerHTML/);
});
