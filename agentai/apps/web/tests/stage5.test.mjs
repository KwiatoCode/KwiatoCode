import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { loadStage5 } from "./load-stage5.mjs";

const { isLocalRequest } = await loadStage5("src/lib/server/local-request.ts");
const request = (headers = {}, method = "GET") => new Request("http://127.0.0.1:3000/api/students", {
  method, headers: { host: "127.0.0.1:3000", ...headers },
});
for (const [label, headers, write, result] of [
  ["local GET", {}, false, true],
  ["local POST", { origin: "http://127.0.0.1:3000", "content-type": "application/json" }, true, true],
  ["remote Host", { host: "evil.example" }, false, false],
  ["missing Origin", { "content-type": "application/json" }, true, false],
  ["CSRF", { origin: "https://evil.example", "content-type": "application/json" }, true, false],
  ["cross-site GET", { "sec-fetch-site": "cross-site" }, false, false],
  ["HTML form", { origin: "http://127.0.0.1:3000", "content-type": "application/x-www-form-urlencoded" }, true, false],
  ["local origin mismatch", { origin: "http://localhost:3000", "content-type": "application/json" }, true, false],
]) test(`local access: ${label}`, () => assert.equal(isLocalRequest(request(headers), write), result));

const { smallJson } = await loadStage5("src/lib/server/small-json.ts");
test("body limit rejects a large untrusted JSON", async () => {
  await assert.rejects(smallJson(new Response('"' + "x".repeat(9000) + '"')));
  assert.deepEqual(await smallJson(Response.json({ test: "Łąź" })), { test: "Łąź" });
});
test("invalid JSON and empty body are rejected", async () => {
  await assert.rejects(smallJson(new Response("not json")));
  await assert.rejects(smallJson(new Response(null)));
});
test("form has no owner selector, service token or client-only storage", () => {
  const form = readFileSync("src/components/students/student-form.tsx", "utf8");
  assert.match(form, /crypto.randomUUID/); assert.match(form, /busy.current/);
  assert.doesNotMatch(form, /owner_id|localStorage|AGENTAI_INTERNAL/);
  assert.match(readFileSync("src/components/students/student-list.tsx", "utf8"), /role="alert"/);
});
test("generated contract exposes no internal owner field", () => {
  assert.doesNotMatch(readFileSync("src/lib/students-contract.ts", "utf8"), /owner_id/);
});
