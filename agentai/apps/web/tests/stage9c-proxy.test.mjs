import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { loadStage5 } from "./load-stage5.mjs";
const { POST } = await loadStage5("src/app/api/materials/[id]/approve/route.ts");
const ready = JSON.parse(readFileSync("tests/fixtures/approved-material.json", "utf8"));
const body = { confirmed: true, expected_hash: ready.content.approval.content_hash };
const directory = mkdtempSync(join(tmpdir(), "approval-"));
writeFileSync(join(directory, "token"), "3".repeat(64));
const originalFetch = globalThis.fetch, old = { ...process.env };
Object.assign(process.env, { AGENTAI_LOCAL_TUTOR_MODE: "1", AGENTAI_INTERNAL_TOKEN_FILE: join(directory, "token"),
  AGENTAI_CONTAINER_MODE: "1", AGENTAI_API_ORIGIN: "http://api:8000" });
const response = (data, status = 200) => Response.json(data, { status, headers: { "x-agentai-service": "agentai-api" } });
function submit(data = body, headers = {}, id = ready.id, suffix = "") {
  const request = new Request(`http://127.0.0.1:3000/api/materials/${id}/approve${suffix}`, { method: "POST",
    headers: { host: "127.0.0.1:3000", origin: "http://127.0.0.1:3000", "content-type": "application/json", ...headers }, body: JSON.stringify(data) });
  return POST(request, { params: Promise.resolve({ id }) });
}
test.after(() => { globalThis.fetch = originalFetch; Object.keys(process.env).filter((k) => !(k in old)).forEach((k) => delete process.env[k]);
  Object.assign(process.env, old); rmSync(directory, { recursive: true }); });
test("approval route uses exact path and server-only token; response is checked", async () => {
  globalThis.fetch = async (url, options) => {
    assert.equal(url, `http://api:8000/materials/${ready.id}/approve`);
    assert.equal(options.method, "POST"); assert.equal(options.cache, "no-store"); assert.equal(options.redirect, "error");
    assert.ok(options.signal); assert.equal(options.headers["X-AgentAI-Internal"], "3".repeat(64));
    assert.deepEqual(JSON.parse(options.body), body); return response(ready);
  };
  const result = await submit(); assert.equal(result.status, 200); assert.deepEqual(await result.json(), ready);
});
test("CSRF, missing confirmation, unknown fields, huge payload, query and bad id fail before API", async () => {
  let calls = 0; globalThis.fetch = async () => { calls++; throw Error("must not fetch"); };
  assert.equal((await submit(body, { origin: "https://evil.example" })).status, 403);
  assert.equal((await submit({ ...body, confirmed: false })).status, 422);
  assert.equal((await submit({ ...body, status: "READY" })).status, 422);
  assert.equal((await submit({ text: "x".repeat(2048) })).status, 400);
  assert.equal((await submit(body, {}, "../x")).status, 404);
  assert.equal((await submit(body, {}, ready.id, "?override=1")).status, 400);
  assert.equal(calls, 0);
});
for (const status of [403, 404, 409, 422, 500]) test(`API error ${status} never claims approval`, async () => {
  globalThis.fetch = async () => response({ secret: "LEAK" }, status);
  const result = await submit(); assert.equal(result.status, status === 500 ? 503 : status);
  assert.doesNotMatch(await result.text(), /LEAK|APPROVED/);
});
test("offline, other service, stale content and false READY are not success", async () => {
  globalThis.fetch = async () => { throw Error("offline"); }; assert.equal((await submit()).status, 503);
  globalThis.fetch = async () => Response.json(ready); assert.equal((await submit()).status, 502);
  for (const value of [{ ...ready, title: "Wrong title" }, { ...ready, status: "DRAFT" },
    { ...ready, content: { ...ready.content, approval: null } }]) {
    globalThis.fetch = async () => response(value); assert.equal((await submit()).status, 502);
  }
  globalThis.fetch = async () => response(ready); assert.equal((await submit({ ...body, expected_hash: "0".repeat(64) })).status, 502);
});
