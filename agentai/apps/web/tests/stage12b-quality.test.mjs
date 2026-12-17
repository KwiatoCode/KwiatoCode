import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { loadStage5 } from "./load-stage5.mjs";
const { lastResponse, stateLabel, mathLabel, costNote, money, trialDate } = await loadStage5("src/lib/ai-live-presentation.ts");
const sample = JSON.parse(readFileSync("tests/fixtures/ai-live-status.json", "utf8"));
const result = { statement: "-7x + 3 = 24", model_answer: "x = 3/7", calculated_answer: "x = -3",
  math_status: "REJECTED", checks: [], scope: "COEFFICIENTS_AND_ANSWER_ONLY" };
const call = { request_id: "44ee3799-e482-410d-a76c-808b9b6b9e60", model: "test-model", difficulty: "P1", state: "COMPLETE",
  created_at: "2026-09-17T16:00:00Z", reserved_grosz: 4, counted_grosz: 1, input_tokens: 185, output_tokens: 27, error_code: null, result };
const status = (calls) => ({ ...sample, settings: { ...sample.settings, model: "test-model" }, calls });

test("rejected math still demonstrates a historical completed response", () => {
  assert.equal(lastResponse(status([call])), call);
  assert.match(stateLabel.COMPLETE, /Odebrano odpowiedź/);
  assert.match(mathLabel.REJECTED, /odrzucone/);
  assert.doesNotMatch(stateLabel.COMPLETE, /poprawna|zatwierdzon/);
});
for (const change of [{ state: "PENDING" }, { state: "UNKNOWN" }, { state: "FAILED" }, { state: "OVERRUN" },
  { result: null }, { model: "another-model" }, { input_tokens: null }, { output_tokens: null }]) {
  test(`no historical confirmation from ${JSON.stringify(change)}`, () => {
    assert.equal(lastResponse(status([{ ...call, ...change }])), null);
  });
}
test("no records means no historical confirmation; settings alone are not a test", () => {
  assert.equal(lastResponse({ ...status([]), ready_for_trial: true, key_present: true }), null);
});
test("choose newest completed record without mutating history or requiring correct math", () => {
  const old = { ...call, created_at: "2025-01-01T00:00:00Z" };
  const calls = [old, call, { ...call, state: "UNKNOWN", created_at: "2026-10-01T00:00:00Z" }];
  const copy = JSON.stringify(calls);
  assert.equal(lastResponse(status(calls)), call); assert.equal(JSON.stringify(calls), copy);
});
test("local costs remain separate from a new reservation", () => {
  assert.equal(money(1), "0,01 zł"); assert.equal(money(4), "0,04 zł");
  assert.match(costNote(call), /nie dodatkowa/);
  assert.match(costNote({ ...call, state: "UNKNOWN" }), /nierozstrzygnięta/);
});
test("trial date uses the named Warsaw timezone", () => {
  assert.match(trialDate("2026-09-17T16:00:00Z"), /18:00/);
});
test("UI makes historical nature, unchanged rejection, and finite history explicit", () => {
  const connection = readFileSync("src/components/ai/live-connection.tsx", "utf8");
  assert.match(connection, /nie bieżący test klucza/); assert.match(connection, /10 wpisach/);
  assert.doesNotMatch(connection, /fetch\(|send\(|api.openai.com/);
  const history = readFileSync("src/components/ai/live-history.tsx", "utf8");
  assert.match(history, /nie została po cichu poprawiona/); assert.match(history, /najwyżej 10/);
  const panel = readFileSync("src/components/ai/live-panel.tsx", "utf8");
  assert.match(panel, /linear-trial-v2/); assert.match(panel, /!confirmed/);
  assert.doesNotMatch(panel, /autoryzacja niepotwierdzona/);
});
