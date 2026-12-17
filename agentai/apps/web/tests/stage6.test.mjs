import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { loadStage5 } from "./load-stage5.mjs";

const { isGenerationRequest, isMockWorksheet } = await loadStage5("src/lib/generator-validate.ts");
const example = JSON.parse(readFileSync("tests/fixtures/mock-preview.json", "utf8"));
const input = example.parameters;

test("mock preview: exact request and response contract", () => {
  assert.equal(isGenerationRequest(input), true);
  assert.equal(isMockWorksheet(example, input), true);
  assert.equal(isMockWorksheet(example, { ...input, seed: 99 }), false);
});
for (const [key, value] of [["count", 0], ["count", 11], ["count", true], ["count", "5"],
  ["count", 1.5], ["seed", -1], ["seed", 1e9], ["duration_minutes", 0], ["difficulty", "P4"],
  ["topic", "OTHER"], ["provider", "openai"], ["difficulty", ["P1"]]]) {
  test(`request rejected: ${key}=${JSON.stringify(value)}`, () => {
    assert.equal(isGenerationRequest({ ...input, [key]: value }), false);
  });
}
const mutations = [
  ["false ready", (x) => { x.status = "READY"; }],
  ["false verified", (x) => { x.questions[0].validator_status = "VERIFIED"; }],
  ["extra owner", (x) => { x.owner_id = "not-public"; }],
  ["missing question", (x) => { x.questions.pop(); }],
  ["wrong points", (x) => { x.total_points += 1; }],
  ["wrong time", (x) => { x.estimated_minutes += 1; }],
  ["duplicate task", (x) => { x.questions[1].statement = x.questions[0].statement; }],
  ["no solution", (x) => { x.questions[0].solution_steps = []; }],
  ["extra question field", (x) => { x.questions[0].secret = "hidden"; }],
  ["wrong template", (x) => { x.template_version = "unknown"; }],
];
for (const [name, mutate] of mutations) {
  test(`response rejected: ${name}`, () => {
    const changed = structuredClone(example); mutate(changed);
    assert.equal(isMockWorksheet(changed), false);
  });
}
test("teacher-only draft, no HTML execution or mock fallback on failure", () => {
  const preview = readFileSync("src/components/generator/worksheet-preview.tsx", "utf8");
  const workspace = readFileSync("src/components/generator/generator-workspace.tsx", "utf8");
  assert.match(preview, /Poprawna walidacja nie zastępuje Twojej decyzji/);
  assert.match(preview, /Szkic nie jest zapisany/);
  assert.match(workspace, /setWorksheet\(null\)/);
  assert.doesNotMatch(preview + workspace, /dangerouslySetInnerHTML|localStorage|sessionStorage/);
});
