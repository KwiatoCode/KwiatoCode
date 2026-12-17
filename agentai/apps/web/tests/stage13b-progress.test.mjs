import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync, mkdtempSync, writeFileSync, rmSync } from "node:fs";
import { join } from "node:path";
import { tmpdir } from "node:os";
import { loadStage5 } from "./load-stage5.mjs";
const { isProgress } = await loadStage5("src/lib/progress-validate.ts");
const { summarizeProgress } = await loadStage5("src/lib/progress-summary.ts");
const { GET } = await loadStage5("src/app/api/students/[id]/progress/route.ts");
const fixture = JSON.parse(readFileSync("tests/fixtures/progress-data.json", "utf8"));
const empty = JSON.parse(readFileSync("tests/fixtures/progress-empty.json", "utf8"));
const id = fixture.student.id, oldEnv = { ...process.env }, oldFetch = globalThis.fetch;
const temp = mkdtempSync(join(tmpdir(), "agentai-progress-")); writeFileSync(join(temp, "token"), "3".repeat(64));
Object.assign(process.env, { AGENTAI_LOCAL_TUTOR_MODE: "1", AGENTAI_INTERNAL_TOKEN_FILE: join(temp, "token"), AGENTAI_CONTAINER_MODE: "1", AGENTAI_API_ORIGIN: "http://api:8000" });
test.after(() => { globalThis.fetch = oldFetch; for (const k of Object.keys(process.env)) if (!(k in oldEnv)) delete process.env[k]; Object.assign(process.env, oldEnv); rmSync(temp, { recursive: true }); });
const req = (query = "", headers = {}) => new Request(`http://127.0.0.1:3000/api/students/${id}/progress${query}`, { headers: { host: "127.0.0.1:3000", ...headers } });
const ctx = (value = id) => ({ params: Promise.resolve({ id: value }) });
const reply = (value = fixture, status = 200) => Response.json(value, { status, headers: { "x-agentai-service": "agentai-api" } });
test("real Python snapshots match JS calculations; empty is not zero performance", () => {
 assert.equal(isProgress(fixture), true); assert.equal(isProgress(empty), true);
 assert.equal(empty.skills[0].seconds_total, null);
});
for (const key of Object.keys(fixture.skills[1]).filter((k) => k !== "skill_id")) test(`forged summary ${key} rejected`, () => {
 const bad = structuredClone(fixture); bad.skills[1][key] = -1; assert.equal(isProgress(bad), false);
});
for (const [key, value] of [["owner_id", "secret"], ["prediction", 99], ["window_limit", 500], ["has_older_records", 1], ["schema_version", "wrong"], ["generated_at", "invalid"], ["has_older_records", true]]) test(`reject root ${key}=${value}`, () => {
 assert.equal(isProgress({ ...fixture, [key]: value }), false);
});
test("cross-student answers, duplicates, false per-assessment grades and unknown skill rejected", () => {
 for (const change of [(x) => x.assessments[0].student_id = crypto.randomUUID(), (x) => x.assessments.push(x.assessments[0]),
   (x) => x.assessments[0].report.skills[0].correct = 0, (x) => x.skills[0].skill_id = "other", (x) => x.skills.reverse()]) {
  const bad = structuredClone(fixture); change(bad); assert.equal(isProgress(bad), false);
 }
});
test("explicit window cap and repeated attempts, never deduplicating by question id", () => {
 const many = structuredClone(fixture); many.assessments = Array.from({ length: 50 }, () => ({ ...structuredClone(fixture.assessments[0]), id: crypto.randomUUID() }));
 many.skills = summarizeProgress(many.assessments); many.has_older_records = true;
 assert.equal(isProgress(many), true); assert.equal(many.skills[1].total, 250);
 many.assessments.push({ ...many.assessments[0], id: crypto.randomUUID() }); many.skills = summarizeProgress(many.assessments);
 assert.equal(isProgress(many), false);
});
test("missing time differs from zero time and null is never auto-filled as measurement", () => {
 const rows = structuredClone(fixture.assessments); for (const a of rows[0].report.items) a.seconds = null;
 assert.equal(summarizeProgress(rows)[1].seconds_total, null);
 rows[0].report.items[0].seconds = 0;
 assert.equal(summarizeProgress(rows)[1].seconds_total, 0); assert.equal(summarizeProgress(rows)[1].timed, 1);
});
test("GET uses local API, token, no-store, limit and timeout with matching student", async () => {
 globalThis.fetch = async (url, options) => { assert.equal(url, `http://api:8000/students/${id}/progress`); assert.equal(options.method, "GET"); assert.equal(options.cache, "no-store"); assert.equal(options.redirect, "error"); assert.equal(options.headers["X-AgentAI-Internal"], "3".repeat(64)); assert.ok(options.signal); return reply(); };
 const result = await GET(req(), ctx()); assert.equal(result.status, 200); assert.equal(result.headers.get("cache-control"), "no-store"); assert.deepEqual(await result.json(), fixture);
});
test("bad ID, foreign origin and query never reach API", async () => {
 let calls = 0; globalThis.fetch = async () => { calls++; return reply(); };
 assert.equal((await GET(req(), ctx("../secret"))).status, 404);
 assert.equal((await GET(req("?owner=x"), ctx())).status, 400);
 assert.equal((await GET(req("", { origin: "https://evil.example" }), ctx())).status, 403);
 assert.equal((await GET(req("", { "sec-fetch-site": "cross-site" }), ctx())).status, 403);
 assert.equal(calls, 0);
});
for (const status of [403, 404, 422, 500, 503]) test(`upstream ${status} not a fabricated empty history`, async () => {
 globalThis.fetch = async () => reply({ detail: "SECRET" }, status);
 const response = await GET(req(), ctx()); assert.equal(response.status, [403, 404].includes(status) ? status : 503);
 assert.doesNotMatch(await response.text(), /SECRET|assessments/);
});
test("wrong identity/service, offline and too-large payloads fail closed", async () => {
 for (const supplier of [async () => reply({ ...empty, student: { ...empty.student, id: crypto.randomUUID() } }),
  async () => Response.json(fixture), async () => { throw Error("offline"); }, async () => reply({ padding: "x".repeat(2000001) })]) {
  globalThis.fetch = supplier; assert.ok([502, 503].includes((await GET(req(), ctx())).status));
 }
});
test("UI read-only, local pagination and explicit limited scope", () => {
 const ui = readFileSync("src/components/progress/progress-panel.tsx", "utf8");
 assert.match(ui, /AbortController/); assert.match(ui, /active = false/); assert.doesNotMatch(ui, /localStorage|ai\/live|method: "POST"|dangerouslySetInnerHTML/);
 const summary = readFileSync("src/components/progress/progress-summary.tsx", "utf8");
 assert.match(summary, /Starsze istnieją/); assert.match(summary, /Brak danych nie oznacza wyniku 0%/); assert.match(summary, /nie prognoza/);
 assert.match(readFileSync("src/components/progress/progress-history.tsx", "utf8"), /slice\(page \* 10/);
});
