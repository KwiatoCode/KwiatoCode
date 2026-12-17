import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { loadStage5 } from "./load-stage5.mjs";

const route = await loadStage5("src/app/api/students/route.ts");
const originalFetch = globalThis.fetch;
const directory = mkdtempSync(join(tmpdir(), "agentai-test5-"));
const tokenFile = join(directory, "token.txt");
writeFileSync(tokenFile, "1".repeat(64));
const oldEnv = { ...process.env };
test.after(() => { globalThis.fetch = originalFetch; process.env = oldEnv; rmSync(directory, { recursive: true }); });
const student = { id: "11111111-1111-4111-8111-111111111111", pseudonym: "Uczeń ŁĄ", exam_year: 2027,
  target_percent: 60, lessons_per_week: 1, study_minutes_per_week: 120, created_at: "2026-09-16T12:00:00Z" };
const page = { items: [student], total: 1, offset: 0, limit: 20 };
function setup() {
  process.env.AGENTAI_LOCAL_TUTOR_MODE = "1"; process.env.AGENTAI_CONTAINER_MODE = "1";
  process.env.AGENTAI_INTERNAL_TOKEN_FILE = tokenFile; process.env.AGENTAI_API_ORIGIN = "http://api:8000";
}
function request(method = "GET", query = "", body = {}) {
  return new Request(`http://127.0.0.1:3000/api/students${query}`, { method,
    headers: { host: "127.0.0.1:3000", origin: "http://127.0.0.1:3000", "content-type": "application/json" },
    body: method === "POST" ? JSON.stringify(body) : undefined });
}
for (const [name, data, status, expected, method] of [
  ["list", page, 200, 200, "GET"], ["create", student, 201, 201, "POST"],
  ["retry", student, 200, 200, "POST"], ["bad body", {}, 200, 502, "GET"],
  ["owner leak", { ...student, owner_id: "secret" }, 201, 502, "POST"],
  ["bad limit", { ...page, limit: 200 }, 200, 502, "GET"],
  ["validation", { detail: "bad" }, 422, 422, "POST"], ["conflict", {}, 409, 409, "POST"],
  ["database failure", { secret: "HIDDEN" }, 500, 503, "GET"],
]) test(`student proxy: ${name}`, async () => {
  setup();
  globalThis.fetch = async (url, init) => {
    assert.match(url, /^http:\/\/api:8000\/students/);
    assert.equal(init.headers["X-AgentAI-Internal"], "1".repeat(64));
    assert.equal(init.redirect, "error");
    return Response.json(data, { status, headers: { "X-AgentAI-Service": "agentai-api" } });
  };
  const response = await route[method](request(method));
  assert.equal(response.status, expected); assert.equal(response.headers.get("cache-control"), "no-store");
  assert.doesNotMatch(await response.text(), /HIDDEN|owner_id|111111111111111111111111111111111111/);
});
test("network failure does not return an empty successful list", async () => {
  setup(); globalThis.fetch = async () => { throw new Error("SECRET"); };
  assert.equal((await route.GET(request())).status, 503);
});
test("unknown query, duplicate query and external API origin are rejected", async () => {
  setup();
  globalThis.fetch = async () => { throw new Error("Must not call fetch"); };
  for (const query of ["?owner_id=x", "?limit=5&limit=4", "?offset=-1", "?limit=51"]) {
    assert.equal((await route.GET(request("GET", query))).status, 400);
  }
  process.env.AGENTAI_API_ORIGIN = "https://evil.example";
  assert.equal((await route.GET(request())).status, 503);
});
