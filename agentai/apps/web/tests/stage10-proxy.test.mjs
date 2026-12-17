import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { loadStage5 } from "./load-stage5.mjs";
const { GET: studentGET } = await loadStage5("src/app/materialy/[id]/uczen/route.ts");
const { GET: teacherGET } = await loadStage5("src/app/materialy/[id]/nauczyciel/route.ts");
const student = JSON.parse(readFileSync("tests/fixtures/edition-student.json", "utf8"));
const teacher = JSON.parse(readFileSync("tests/fixtures/edition-teacher.json", "utf8"));
const dir = mkdtempSync(join(tmpdir(), "edition-")), previous = { ...process.env }, savedFetch = globalThis.fetch;
writeFileSync(join(dir, "token"), "3".repeat(64));
Object.assign(process.env, { AGENTAI_LOCAL_TUTOR_MODE: "1", AGENTAI_INTERNAL_TOKEN_FILE: join(dir, "token"),
  AGENTAI_CONTAINER_MODE: "1", AGENTAI_API_ORIGIN: "http://api:8000" });
const reply = (body, status = 200) => Response.json(body, { status, headers: { "x-agentai-service": "agentai-api" } });
const call = (fn = studentGET, suffix = "", headers = {}, id = student.id) => fn(new Request(`http://127.0.0.1:3000/materialy/${id}/uczen${suffix}`,
  { headers: { host: "127.0.0.1:3000", ...headers } }), { params: Promise.resolve({ id }) });
test.after(() => { globalThis.fetch = savedFetch; Object.keys(process.env).filter((k) => !(k in previous)).forEach((k) => delete process.env[k]);
  Object.assign(process.env, previous); rmSync(dir, { recursive: true }); });
for (const audience of ["student", "teacher"]) test(`${audience} route requests only its own edition and supports separate download`, async () => {
  globalThis.fetch = async (url, options) => {
    assert.equal(url, `http://api:8000/materials/${student.id}/editions/${audience}`);
    assert.equal(options.headers["X-AgentAI-Internal"], "3".repeat(64)); assert.equal(options.cache, "no-store");
    assert.equal(options.redirect, "error"); assert.ok(options.signal); return reply(audience === "student" ? student : teacher);
  };
  const fn = audience === "student" ? studentGET : teacherGET;
  const page = await call(fn), file = await call(fn, "?download=1");
  assert.equal(page.status, 200); assert.equal(file.status, 200);
  assert.equal(page.headers.get("cache-control"), "no-store"); assert.match(page.headers.get("content-type"), /text\/html; charset=utf-8/);
  assert.match(page.headers.get("content-security-policy"), /script-src 'none'/);
  assert.equal(page.headers.get("content-disposition"), null);
  assert.match(file.headers.get("content-disposition"), /attachment; filename="agentai-.+\.html"/);
  assert.equal(await file.text(), await page.text());
});
test("wrong ID, unknown query, duplicate query and foreign request fail before API", async () => {
  let calls = 0; globalThis.fetch = async () => { calls++; throw Error("must not run"); };
  for (const suffix of ["?audience=teacher", "?download=1&download=1", "?download=0"]) assert.equal((await call(studentGET, suffix)).status, 400);
  assert.equal((await call(studentGET, "", {}, "invalid")).status, 404);
  assert.equal((await call(studentGET, "", { "sec-fetch-site": "cross-site" })).status, 403);
  assert.equal((await call(studentGET, "", { origin: "https://other.example" })).status, 403);
  assert.equal(calls, 0);
});
for (const code of [403, 404, 409, 500]) test(`upstream ${code} does not leak error data or masquerade as a document`, async () => {
  globalThis.fetch = async () => reply({ secret: "SECRET" }, code);
  const response = await call(studentGET, "?download=1");
  assert.equal(response.status, code === 500 ? 503 : code);
  assert.equal(response.headers.get("content-disposition"), null);
  assert.doesNotMatch(await response.text(), /SECRET|x = 10/);
});
test("offline, malformed, cross-audience and answer-contaminated payloads fail closed", async () => {
  globalThis.fetch = async () => { throw Error("offline"); }; assert.equal((await call()).status, 503);
  for (const data of [teacher, { ...student, answer: "SECRET" }, { ...student, questions: teacher.questions }]) {
    globalThis.fetch = async () => reply(data); const response = await call();
    assert.equal(response.status, 502); assert.doesNotMatch(await response.text(), /SECRET|x = 10/);
  }
});
