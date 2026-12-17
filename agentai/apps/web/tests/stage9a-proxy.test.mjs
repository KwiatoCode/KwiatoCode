import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { loadStage5 } from "./load-stage5.mjs";
const { GET, POST } = await loadStage5("src/app/api/materials/route.ts");
const { GET: DETAIL } = await loadStage5("src/app/api/materials/[id]/route.ts");
const material = JSON.parse(readFileSync("tests/fixtures/material.json", "utf8"));
const input = { request_id: material.id, title: material.title, worksheet: material.content.worksheet };
const summary = Object.fromEntries(Object.entries(material).filter(([key]) => key !== "content"));
const directory = mkdtempSync(join(tmpdir(), "agentai-stage9a-"));
writeFileSync(join(directory, "token"), "4".repeat(64));
const originalFetch = globalThis.fetch, previous = { ...process.env };
Object.assign(process.env, { AGENTAI_LOCAL_TUTOR_MODE: "1", AGENTAI_INTERNAL_TOKEN_FILE: join(directory, "token"),
  AGENTAI_CONTAINER_MODE: "1", AGENTAI_API_ORIGIN: "http://api:8000" });
function request(body, suffix = "", headers = {}) {
  return new Request(`http://127.0.0.1:3000/api/materials${suffix}`, { method: body ? "POST" : "GET",
    headers: { host: "127.0.0.1:3000", origin: "http://127.0.0.1:3000", "content-type": "application/json", ...headers }, body: body ? JSON.stringify(body) : undefined });
}
const response = (body, status = 200) => Response.json(body, { status, headers: { "x-agentai-service": "agentai-api" } });
test.after(() => {
  globalThis.fetch = originalFetch;
  for (const key of Object.keys(process.env)) if (!(key in previous)) delete process.env[key];
  Object.assign(process.env, previous); rmSync(directory, { recursive: true });
});
test("material save/list/detail use actual routes, token, no-store, timeout and confirmed identity", async () => {
  globalThis.fetch = async (url, options) => {
    assert.equal(options.headers["X-AgentAI-Internal"], "4".repeat(64));
    assert.equal(options.cache, "no-store"); assert.equal(options.redirect, "error"); assert.ok(options.signal);
    if (options.method === "POST") { assert.equal(url, "http://api:8000/materials"); assert.deepEqual(JSON.parse(options.body), input); return response(material, 201); }
    return response(url.includes("?") ? { items: [summary], total: 1, offset: 0, limit: 20 } : material);
  };
  assert.equal((await POST(request(input))).status, 201);
  assert.equal((await GET(request())).status, 200);
  assert.equal((await DETAIL(request(), { params: Promise.resolve({ id: material.id }) })).status, 200);
});
test("foreign origin, supplied report, oversized body and unexpected query never call API", async () => {
  globalThis.fetch = async () => { throw Error("must not fetch"); };
  assert.equal((await POST(request(input, "", { origin: "https://evil.example" }))).status, 403);
  assert.equal((await POST(request({ ...input, report: {} }))).status, 422);
  assert.equal((await POST(request({ worksheet: "x".repeat(192 * 1024 + 1) }))).status, 400);
  assert.equal((await GET(request(undefined, "?offset=0&offset=1"))).status, 400);
  assert.equal((await GET(request(undefined, "?offset=-1"))).status, 422);
  assert.equal((await DETAIL(request(), { params: Promise.resolve({ id: "../secrets" }) })).status, 404);
});
for (const status of [403, 404, 409, 422, 500]) test(`upstream failure ${status} is not success or a data leak`, async () => {
  globalThis.fetch = async () => response({ detail: "SECRET" }, status);
  const actual = await POST(request(input));
  assert.equal(actual.status, status === 500 ? 503 : status); assert.doesNotMatch(await actual.text(), /SECRET|VERIFIED/);
});
test("offline, wrong service, false READY and wrong id fail closed", async () => {
  globalThis.fetch = async () => { throw Error("offline"); }; assert.equal((await POST(request(input))).status, 503);
  globalThis.fetch = async () => Response.json(material); assert.equal((await POST(request(input))).status, 502);
  for (const changed of [{ ...material, status: "READY" }, { ...material, id: crypto.randomUUID() }]) {
    globalThis.fetch = async () => response(changed, 201); assert.equal((await POST(request(input))).status, 502);
  }
});
