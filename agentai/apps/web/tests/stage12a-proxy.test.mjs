import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync, mkdtempSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { loadStage5 } from "./load-stage5.mjs";
const { GET } = await loadStage5("src/app/api/ai/status/route.ts");
const sample = JSON.parse(readFileSync("tests/fixtures/ai-status.json", "utf8"));
const dir = mkdtempSync(join(tmpdir(), "agentai-12a-"));
writeFileSync(join(dir, "token"), "5".repeat(64));
const originalFetch = globalThis.fetch; const previous = { ...process.env };
Object.assign(process.env, { AGENTAI_LOCAL_TUTOR_MODE: "1", AGENTAI_CONTAINER_MODE: "1",
  AGENTAI_API_ORIGIN: "http://api:8000", AGENTAI_INTERNAL_TOKEN_FILE: join(dir, "token") });
const request = (headers = {}, query = "") => new Request(`http://127.0.0.1:3000/api/ai/status${query}`,
  { headers: { Host: "127.0.0.1:3000", ...headers } });
const response = (data = sample, status = 200) => Response.json(data,
  { status, headers: { "x-agentai-service": "agentai-api" } });
test.after(() => {
  globalThis.fetch = originalFetch;
  for (const key of Object.keys(process.env)) if (!(key in previous)) delete process.env[key];
  Object.assign(process.env, previous); rmSync(dir, { recursive: true });
});
test("only internal API receives the request; no provider contact", async () => {
  globalThis.fetch = async (url, options) => {
    assert.equal(url, "http://api:8000/ai/status"); assert.equal(options.method, "GET");
    assert.equal(options.cache, "no-store"); assert.equal(options.redirect, "error");
    assert.equal(options.headers["X-AgentAI-Internal"], "5".repeat(64));
    assert.ok(options.signal); return response();
  };
  const result = await GET(request()); assert.equal(result.status, 200);
  assert.equal(result.headers.get("cache-control"), "no-store");
  assert.deepEqual(await result.json(), sample);
});
test("foreign requests and queries fail before upstream", async () => {
  globalThis.fetch = () => { throw new Error("Do not fetch"); };
  assert.equal((await GET(request({ Origin: "https://evil.example" }))).status, 403);
  assert.equal((await GET(request({ Host: "evil.example" }))).status, 403);
  assert.equal((await GET(request({}, "?api_key=SECRET"))).status, 400);
});
for (const status of [403, 404, 500, 503]) test(`upstream ${status} is not readiness`, async () => {
  globalThis.fetch = async () => response({ detail: "SECRET" }, status);
  const result = await GET(request()); assert.equal(result.status, status === 403 ? 403 : 503);
  assert.doesNotMatch(await result.text(), /SECRET/);
});
test("offline or forged data cannot appear as an active model", async () => {
  globalThis.fetch = async () => { throw new Error("Offline"); };
  assert.equal((await GET(request())).status, 503);
  for (const data of [{ ...sample, remote_calls_enabled: true }, { ...sample, api_key: "SECRET" }]) {
    globalThis.fetch = async () => response(data);
    const result = await GET(request()); assert.equal(result.status, 502);
    assert.doesNotMatch(await result.text(), /SECRET/);
  }
  globalThis.fetch = async () => Response.json(sample);
  assert.equal((await GET(request())).status, 502);
});
test("external API origin is blocked", async () => {
  process.env.AGENTAI_API_ORIGIN = "https://api.openai.com";
  assert.equal((await GET(request())).status, 503);
  process.env.AGENTAI_API_ORIGIN = "http://api:8000";
});
