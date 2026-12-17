import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { loadStage5 } from "./load-stage5.mjs";

const { POST } = await loadStage5("src/app/api/generation/preview/route.ts");
const example = JSON.parse(readFileSync("tests/fixtures/mock-preview.json", "utf8"));
const directory = mkdtempSync(join(tmpdir(), "agentai-stage6-"));
writeFileSync(join(directory, "token"), "3".repeat(64));
const originalFetch = globalThis.fetch;
const previous = { ...process.env };
process.env.AGENTAI_LOCAL_TUTOR_MODE = "1";
process.env.AGENTAI_INTERNAL_TOKEN_FILE = join(directory, "token");
process.env.AGENTAI_CONTAINER_MODE = "1";
process.env.AGENTAI_API_ORIGIN = "http://api:8000";
function request(data = example.parameters, changes = {}, query = "") {
  return new Request(`http://127.0.0.1:3000/api/generation/preview${query}`, {
    method: "POST", headers: { host: "127.0.0.1:3000", origin: "http://127.0.0.1:3000",
      "content-type": "application/json", ...changes }, body: JSON.stringify(data),
  });
}
test.after(() => {
  globalThis.fetch = originalFetch;
  for (const key of Object.keys(process.env)) if (!(key in previous)) delete process.env[key];
  Object.assign(process.env, previous);
  rmSync(directory, { recursive: true });
});
test("proxy uses token server-side, exact endpoint and no-store", async () => {
  globalThis.fetch = async (url, options) => {
    assert.equal(url, "http://api:8000/generation/preview");
    assert.equal(options.headers["X-AgentAI-Internal"], "3".repeat(64));
    assert.equal(options.cache, "no-store"); assert.equal(options.redirect, "error");
    assert.deepEqual(JSON.parse(options.body), example.parameters);
    return Response.json(example, { headers: { "x-agentai-service": "agentai-api" } });
  };
  const response = await POST(request());
  assert.equal(response.status, 200); assert.equal(response.headers.get("cache-control"), "no-store");
  assert.deepEqual(await response.json(), example);
});
test("local gate, malformed fields, size and query fail before API", async () => {
  globalThis.fetch = async () => { throw new Error("Should not fetch"); };
  assert.equal((await POST(request(undefined, { origin: "https://evil.example" }))).status, 403);
  assert.equal((await POST(request(undefined, { host: "evil.example" }))).status, 403);
  assert.equal((await POST(request({ ...example.parameters, count: 99 }))).status, 422);
  assert.equal((await POST(request({ content: "x".repeat(5000) }))).status, 400);
  assert.equal((await POST(request(undefined, {}, "?seed=1"))).status, 400);
});
for (const status of [403, 422, 500]) {
  test(`API failure ${status} is not success and never leaks body`, async () => {
    globalThis.fetch = async () => Response.json({ detail: "SECRET" }, {
      status, headers: { "x-agentai-service": "agentai-api" },
    });
    const response = await POST(request());
    assert.equal(response.status, status === 500 ? 503 : status);
    assert.doesNotMatch(await response.text(), /SECRET/);
  });
}
test("network failure is 503 with no fabricated template result", async () => {
  globalThis.fetch = async () => { throw new TypeError("Offline"); };
  const response = await POST(request()); assert.equal(response.status, 503);
  assert.equal("questions" in await response.json(), false);
});
test("wrong result identity, parameters and content are rejected", async () => {
  for (const wrong of [Response.json(example), Response.json({ ...example, total_points: -1 }, {
    headers: { "x-agentai-service": "agentai-api" },
  }), Response.json({ ...example, parameters: { ...example.parameters, seed: 2 } }, {
    headers: { "x-agentai-service": "agentai-api" },
  })]) {
    globalThis.fetch = async () => wrong;
    assert.equal((await POST(request())).status, 502);
  }
});
test("unapproved remote API origin is rejected", async () => {
  process.env.AGENTAI_API_ORIGIN = "http://169.254.169.254";
  assert.equal((await POST(request())).status, 503);
  process.env.AGENTAI_API_ORIGIN = "http://api:8000";
});
