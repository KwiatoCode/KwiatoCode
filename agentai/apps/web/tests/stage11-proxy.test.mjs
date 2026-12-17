import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { loadStage5 } from "./load-stage5.mjs";
const { pdfDocument } = await loadStage5("src/lib/server/pdf-document.ts");
const { PdfBusyError } = await loadStage5("src/lib/server/pdf-process.ts");
const student = JSON.parse(readFileSync("tests/fixtures/edition-student.json", "utf8"));
const teacher = JSON.parse(readFileSync("tests/fixtures/edition-teacher.json", "utf8"));
const dir = mkdtempSync(join(tmpdir(), "pdf-test-")), previous = { ...process.env }, savedFetch = globalThis.fetch;
writeFileSync(join(dir, "token"), "3".repeat(64));
Object.assign(process.env, { AGENTAI_LOCAL_TUTOR_MODE: "1", AGENTAI_INTERNAL_TOKEN_FILE: join(dir, "token"),
  AGENTAI_CONTAINER_MODE: "1", AGENTAI_API_ORIGIN: "http://api:8000" });
const response = (data, status = 200) => Response.json(data, { status, headers: { "x-agentai-service": "agentai-api" } });
let renders = 0;
const bytes = new TextEncoder().encode("%PDF-fake-used-only-to-test-transport");
const renderer = async () => { renders++; return bytes; };
const call = (audience = "student", suffix = "", headers = {}, id = student.id, engine = renderer) =>
  pdfDocument(new Request(`http://127.0.0.1:3000/materialy/${id}/uczen/pdf${suffix}`, {
    headers: { host: "127.0.0.1:3000", ...headers } }), id, audience, engine);
test.after(() => { globalThis.fetch = savedFetch;
  Object.keys(process.env).filter((k) => !(k in previous)).forEach((k) => delete process.env[k]);
  Object.assign(process.env, previous); rmSync(dir, { recursive: true }); });
for (const audience of ["student", "teacher"]) test(`PDF ${audience}: only matching projection, inline and download`, async () => {
  globalThis.fetch = async (url, options) => {
    assert.equal(url, `http://api:8000/materials/${student.id}/editions/${audience}`);
    assert.equal(options.cache, "no-store"); assert.equal(options.headers["X-AgentAI-Internal"], "3".repeat(64));
    return response(audience === "student" ? student : teacher);
  };
  for (const suffix of ["", "?download=1"]) {
    const result = await call(audience, suffix); assert.equal(result.status, 200);
    assert.equal(result.headers.get("content-type"), "application/pdf");
    assert.equal(result.headers.get("cache-control"), "no-store");
    assert.match(result.headers.get("content-disposition"), new RegExp(`^${suffix ? "attachment" : "inline"};.*\.pdf"$`));
    assert.deepEqual(new Uint8Array(await result.arrayBuffer()), bytes);
  }
});
test("foreign origins, invalid ID and arbitrary PDF options fail before upstream or renderer", async () => {
  let calls = 0; globalThis.fetch = async () => { calls++; throw Error("unexpected"); }; const before = renders;
  for (const suffix of ["?url=http://evil", "?audience=teacher", "?download=1&download=1"]) assert.equal((await call("student", suffix)).status, 400);
  assert.equal((await call("student", "", {}, "bad")).status, 404);
  assert.equal((await call("student", "", { "sec-fetch-site": "cross-site" })).status, 403);
  assert.equal(calls, 0); assert.equal(renders, before);
});
for (const status of [403, 404, 409, 500]) test(`upstream ${status}: no PDF and no raw diagnostics`, async () => {
  const before = renders; globalThis.fetch = async () => response({ secret: "PRIVATE" }, status);
  const result = await call("student", "?download=1"); assert.equal(result.status, status === 500 ? 503 : status);
  assert.equal(result.headers.get("content-disposition"), null); assert.doesNotMatch(await result.text(), /PRIVATE/);
  assert.equal(renders, before);
});
test("cross-audience or contaminated JSON is never sent to PDF renderer", async () => {
  const before = renders;
  for (const data of [teacher, { ...student, secret: "PRIVATE" }, { ...student, questions: teacher.questions }]) {
    globalThis.fetch = async () => response(data); assert.equal((await call()).status, 502);
  }
  assert.equal(renders, before);
});
test("network, browser failure and overload have explicit error statuses without attachment", async () => {
  globalThis.fetch = async () => { throw Error("PRIVATE"); }; assert.equal((await call()).status, 503);
  globalThis.fetch = async () => response(student);
  for (const [error, status] of [[Error("PRIVATE"), 503], [new PdfBusyError(), 429]]) {
    const result = await call("student", "", {}, student.id, async () => { throw error; });
    assert.equal(result.status, status); assert.equal(result.headers.get("content-disposition"), null);
    assert.doesNotMatch(await result.text(), /PRIVATE/);
  }
});
