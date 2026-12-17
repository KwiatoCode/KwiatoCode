import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { loadStage5 } from "./load-stage5.mjs";
const { POST } = await loadStage5("src/app/api/generation/validate/route.ts");
const worksheet = JSON.parse(readFileSync("tests/fixtures/mock-preview.json", "utf8"));
const report = JSON.parse(readFileSync("tests/fixtures/math-report.json", "utf8"));
const directory = mkdtempSync(join(tmpdir(), "agentai-stage8-"));
writeFileSync(join(directory, "token"), "4".repeat(64));
const originalFetch = globalThis.fetch, previous = { ...process.env };
Object.assign(process.env, { AGENTAI_LOCAL_TUTOR_MODE: "1", AGENTAI_INTERNAL_TOKEN_FILE: join(directory, "token"),
  AGENTAI_CONTAINER_MODE: "1", AGENTAI_API_ORIGIN: "http://api:8000" });
function request(data = { worksheet }, changes = {}, query = "") {
  return new Request(`http://127.0.0.1:3000/api/generation/validate${query}`, {
    method: "POST", headers: { host: "127.0.0.1:3000", origin: "http://127.0.0.1:3000", "content-type": "application/json", ...changes }, body: JSON.stringify(data),
  });
}
const response = (body, status = 200) => Response.json(body, { status, headers: { "x-agentai-service": "agentai-api" } });
test.after(() => {
  globalThis.fetch = originalFetch;
  for (const key of Object.keys(process.env)) if (!(key in previous)) delete process.env[key];
  Object.assign(process.env, previous); rmSync(directory, { recursive: true });
});
test("valid live proxy contract uses exact path, token, no-store and bounded timeout", async () => {
  globalThis.fetch = async (url, options) => {
    assert.equal(url, "http://api:8000/generation/validate");
    assert.equal(options.headers["X-AgentAI-Internal"], "4".repeat(64));
    assert.equal(options.cache, "no-store"); assert.equal(options.redirect, "error");
    assert.deepEqual(JSON.parse(options.body), { worksheet });
    return response(report);
  };
  const actual = await POST(request()); assert.equal(actual.status, 200);
  assert.deepEqual(await actual.json(), report); assert.equal(actual.headers.get("cache-control"), "no-store");
});
test("request origin, body size, schema and injected status fail before API", async () => {
  globalThis.fetch = async () => { throw Error("must not fetch"); };
  assert.equal((await POST(request(undefined, { origin: "https://evil.example" }))).status, 403);
  assert.equal((await POST(request(undefined, { host: "evil.example" }))).status, 403);
  assert.equal((await POST(request({ worksheet, status: "VERIFIED" }))).status, 422);
  assert.equal((await POST(request({ worksheet: "x".repeat(192 * 1024 + 1) }))).status, 400);
  assert.equal((await POST(request(undefined, {}, "?approve=1"))).status, 400);
});
for (const status of [403, 422, 500]) test(`upstream ${status} is not a fabricated result`, async () => {
  globalThis.fetch = async () => response({ detail: "SECRET" }, status);
  const actual = await POST(request()); assert.equal(actual.status, status === 500 ? 503 : status);
  assert.doesNotMatch(await actual.text(), /SECRET|VERIFIED/);
});
test("offline, wrong identity and stale report fail closed", async () => {
  globalThis.fetch = async () => { throw TypeError("offline"); };
  assert.equal((await POST(request())).status, 503);
  globalThis.fetch = async () => Response.json(report);
  assert.equal((await POST(request())).status, 502);
  globalThis.fetch = async () => response({ ...report, worksheet_hash: "0".repeat(64) });
  assert.equal((await POST(request())).status, 502);
  process.env.AGENTAI_API_ORIGIN = "http://169.254.169.254";
  assert.equal((await POST(request())).status, 503);
});
