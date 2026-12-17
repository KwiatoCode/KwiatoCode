import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { loadStage5 } from "./load-stage5.mjs";
const { isTrialRequest, isLiveStatus, isCallView } = await loadStage5("src/lib/ai-live-validate.ts");
const sample = JSON.parse(readFileSync("tests/fixtures/ai-live-status.json", "utf8"));
const request = { request_id: "55555555-5555-4555-8555-555555555555", difficulty: "P1", policy_hash: "a".repeat(64), confirm_paid: true };
test("exact generated status and explicit request contract", () => {
  assert.ok(isLiveStatus(sample)); assert.ok(isTrialRequest(request));
});
for (const change of [{confirm_paid:false},{confirm_paid:1},{difficulty:"P4"},{request_id:"invalid"},{policy_hash:"0"},{key:"SECRET"}]) {
  test(`request rejects ${JSON.stringify(change)}`, () => assert.equal(isTrialRequest({...request,...change}),false));
}
for (const change of [{stage:"12a"},{ready_for_trial:true},{key_present:1},{api_key:"SECRET"},{reservation_grosz:-1},{calls:[{result:"FAKE"}]}]) {
  test(`status rejects ${JSON.stringify(change)}`, () => assert.equal(isLiveStatus({...sample,...change}),false));
}
const call = {request_id:request.request_id,model:"test-model",difficulty:"P1",state:"UNKNOWN",created_at:"2026-09-17T00:00:00Z",
  reserved_grosz:4,counted_grosz:4,input_tokens:null,output_tokens:null,error_code:"PROVIDER_UNCONFIRMED",result:null};
test("unknown call remains charged, is not fabricated math",()=>{assert.ok(isCallView(call));assert.equal(isCallView({...call,result:{math_status:"VERIFIED"}}),false);});
test("UI keeps UUID but never credentials, model contact or automatic send",()=>{
 const hook=readFileSync("src/components/ai/use-live-ai.ts","utf8");
 assert.match(hook,/sessionStorage.setItem/);assert.match(hook,/policy_hash/);
 assert.doesNotMatch(hook,/api.openai.com|OPENAI_API_KEY|type="password"/);
 const panel=readFileSync("src/components/ai/live-panel.tsx","utf8");
 assert.match(panel,/!confirmed/);assert.match(panel,/window.confirm/);assert.match(panel,/nie tworzy karty pracy/);
});
