import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { loadStage5 } from "./load-stage5.mjs";
const { isAIStatus } = await loadStage5("src/lib/ai-validate.ts");
const sample = JSON.parse(readFileSync("tests/fixtures/ai-status.json", "utf8"));

test("AI status accepts only config-only mock; planned limits are not charges", () => {
  assert.equal(isAIStatus(sample), true);
  const next = structuredClone(sample);
  Object.assign(next.settings, { planned_model: "example-model", operation_limit_grosz: 10,
    day_limit_grosz: 100, month_limit_grosz: 500 });
  assert.equal(isAIStatus(next), true);
});
for (const change of [
  { active_provider: "openai" }, { remote_calls_enabled: true }, { remote_calls_enabled: 0 },
  { integration_status: "CONNECTED" }, { api_key: "SECRET" }, { stage: "12b" },
]) test(`reject false AI status: ${Object.keys(change)[0]}=${String(Object.values(change)[0])}`, () => {
  assert.equal(isAIStatus({ ...sample, ...change }), false);
});
for (const change of [
  { allow_paid_calls: true }, { allow_paid_calls: 0 }, { max_retries: false }, { max_retries: 1 },
  { planned_model: "sk-secret" }, { planned_model: "bad\nmodel" }, { planned_model: "" },
  { operation_limit_grosz: true }, { day_limit_grosz: 1 }, { max_output_tokens: 8193 },
  { api_key: "SECRET" }, { operation_limit_grosz: -1 }, { timeout_seconds: 121 },
]) test(`reject invalid settings: ${JSON.stringify(change)}`, () => {
  assert.equal(isAIStatus({ ...sample, settings: { ...sample.settings, ...change } }), false);
});
test("settings UI never asks for a credential and does not claim an active model", () => {
  const client = readFileSync("src/components/ai/ai-configuration.tsx", "utf8");
  assert.match(client, /\/api\/ai\/status/); assert.match(client, /AbortController/);
  assert.doesNotMatch(client, /OPENAI_API_KEY|type="password"|api.openai.com/);
  assert.match(readFileSync("src/components/ai/ai-policy-details.tsx", "utf8"), /nie jest połączony/);
});
