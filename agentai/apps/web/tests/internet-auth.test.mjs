import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { loadStage5 } from "./load-stage5.mjs";
const { isLocalRequest, serviceHeaders } = await loadStage5("src/lib/server/local-request.ts");
const { authUpstream } = await loadStage5("src/lib/server/auth-upstream.ts");
const previous = { ...process.env }, originalFetch = globalThis.fetch;
const dir = mkdtempSync(join(tmpdir(), "agentai-internet-"));
writeFileSync(join(dir, "token"), "1".repeat(64));
Object.assign(process.env, { AGENTAI_ACCESS_MODE: "internet", AGENTAI_PUBLIC_ORIGIN: "https://tutor.example.test",
  AGENTAI_INTERNAL_TOKEN_FILE: join(dir, "token"), AGENTAI_CONTAINER_MODE: "1", AGENTAI_API_ORIGIN: "http://api:8000" });
const token = "a".repeat(64);
const request = headers => new Request("https://tutor.example.test/api/auth/login", { headers: { Host: "tutor.example.test", Origin: "https://tutor.example.test", "Content-Type": "application/json", ...headers } });
const upstream = (body, status = 200, extra = {}) => Response.json(body, { status, headers: { "X-AgentAI-Service": "agentai-api", ...extra } });
test.after(() => { globalThis.fetch = originalFetch; for (const key of Object.keys(process.env)) if (!(key in previous)) delete process.env[key]; Object.assign(process.env, previous); rmSync(dir, { recursive: true }); });

test("internet writes require exact HTTPS origin and host", () => {
  assert.equal(isLocalRequest(request({}), true), true);
  for (const headers of [{ Host: "localhost:3000" }, { Origin: "http://tutor.example.test" }, { Origin: "https://evil.example" }, { "Sec-Fetch-Site": "cross-site" }, { "Content-Type": "text/plain" }])
    assert.equal(isLocalRequest(request(headers), true), false);
});
test("session bridge forwards only the opaque session and fixed origin", async () => {
  assert.deepEqual(await serviceHeaders(token), { "X-AgentAI-Internal": "1".repeat(64), Cookie: `__Host-agentai_session=${token}`, Origin: "https://tutor.example.test" });
  assert.equal((await serviceHeaders("")).Cookie, undefined);
  await assert.rejects(() => serviceHeaders("attacker; role=TEACHER"));
});
test("login cookie is Secure HttpOnly Strict and never appears in JSON", async () => {
  globalThis.fetch = async (url, options) => {
    assert.equal(url, "http://api:8000/auth/login");
    assert.equal(options.redirect, "error"); assert.equal(options.cache, "no-store");
    assert.equal(options.headers.Origin, "https://tutor.example.test");
    return upstream({ role: "STUDENT", must_change_password: true }, 200, { "Set-Cookie": `__Host-agentai_session=${token}; Path=/; Secure; HttpOnly; SameSite=Strict` });
  };
  const result = await authUpstream("login", { username: "learner", password: "test-only-password" }, "");
  assert.equal(result.status, 200); assert.ok(result.headers.get("set-cookie"));
  assert.doesNotMatch(await result.text(), new RegExp(token));
});
test("insecure or domain-wide session cookie is rejected", async () => {
  for (const cookie of [`__Host-agentai_session=${token}; HttpOnly; SameSite=Strict`, `__Host-agentai_session=${token}; Secure; HttpOnly; SameSite=Strict; Domain=.example.test`]) {
    globalThis.fetch = async () => upstream({ role: "TEACHER", must_change_password: false }, 200, { "Set-Cookie": cookie });
    const result = await authUpstream("login", {}, ""); assert.equal(result.status, 503); assert.equal(result.headers.get("set-cookie"), null);
  }
});
test("upstream failures never echo passwords or server diagnostics", async () => {
  for (const code of [401, 403, 429, 500]) {
    globalThis.fetch = async () => upstream({ detail: "SECRET", password: "SECRET" }, code);
    const response = await authUpstream("login", {}, "");
    assert.equal(response.status, code === 500 ? 503 : code); assert.doesNotMatch(await response.text(), /SECRET/);
  }
});
test("unknown role or extra identity data is rejected", async () => {
  for (const identity of [{ role: "ADMIN", must_change_password: false }, { role: "TEACHER", must_change_password: false, password: "SECRET" }]) {
    globalThis.fetch = async () => upstream(identity);
    assert.equal((await authUpstream("me", undefined, token)).status, 503);
  }
});
test("invalid access mode fails closed", async () => {
  process.env.AGENTAI_ACCESS_MODE = "internte";
  try { assert.equal(isLocalRequest(request({}), true), false); assert.equal((await authUpstream("me", undefined, token)).status, 503); }
  finally { process.env.AGENTAI_ACCESS_MODE = "internet"; }
});
