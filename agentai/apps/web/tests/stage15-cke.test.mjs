import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync, mkdtempSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { loadStage5 } from "./load-stage5.mjs";
const validation = await loadStage5("src/lib/cke-validate.ts");
const { GET } = await loadStage5("src/app/api/cke/sources/route.ts");
const { GET: historyGET } = await loadStage5("src/app/api/cke/sources/[id]/route.ts");
const { fetchSources, fetchSourceHistory } = await loadStage5("src/lib/cke-client.ts");
const page = JSON.parse(readFileSync("tests/fixtures/cke-page.json", "utf8"));
const filters = { q: "", kind: null, year: null, offset: 0 };
const history = { schema_version: "cke-source-history-v1", catalog_sha256: page.catalog_sha256, source_id: page.items[0].id, versions: [page.items[0]] };
const oldEnv = { ...process.env }, oldFetch = globalThis.fetch;
const temp = mkdtempSync(join(tmpdir(), "cke-contract-"));
writeFileSync(join(temp, "token"), "c".repeat(64));
Object.assign(process.env, { AGENTAI_LOCAL_TUTOR_MODE: "1", AGENTAI_INTERNAL_TOKEN_FILE: join(temp, "token"), AGENTAI_CONTAINER_MODE: "1", AGENTAI_API_ORIGIN: "http://api:8000" });
test.after(() => { globalThis.fetch = oldFetch; for (const key of Object.keys(process.env)) if (!(key in oldEnv)) delete process.env[key]; Object.assign(process.env, oldEnv); rmSync(temp, { recursive: true }); });
const request = (query = "", headers = {}) => new Request("http://127.0.0.1:3000/api/cke/sources" + query, { headers: { host: "127.0.0.1:3000", ...headers } });
const reply = (data, status = 200) => Response.json(data, { status, headers: { "x-agentai-service": "agentai-api" } });
const context = (id = history.source_id) => ({ params: Promise.resolve({ id }) });

test("public fixture, query normalization and complete revision history", () => {
  assert.ok(validation.isSourcePage(page)); assert.ok(validation.isSourceHistory(history));
  assert.deepEqual(validation.parseSourceFilters(new URLSearchParams("q=%20maj%20&year=2026&kind=ARKUSZ")), { ...filters, q: "maj", year: 2026, kind: "ARKUSZ" });
  assert.ok(validation.isSourceHistory({ ...history, versions: [{ ...history.versions[0], revision: 2 }, history.versions[0]] }));
  assert.equal(validation.isSourceHistory({ ...history, versions: [{ ...history.versions[0], revision: 2 }] }), false);
});

for (const url of ["javascript:alert(1)", "file:///etc/passwd", "http://cke.gov.pl/images/a.pdf",
  "https://cke.gov.pl.evil.example/images/a.pdf", "https://cke.gov.pl@evil.example/images/a.pdf",
  "https://cke.gov.pl:443/images/a.pdf", "https://cke.gov.pl/images/../private",
  "https://cke.gov.pl/images/%2e%2e/x", "https://127.0.0.1/x", "https://egzaminy.gov.pl/foreign/x",
  "https://cke.gov.pl/images/a.pdf#x"]) test("reject unsafe source URL: " + url, () => {
  assert.equal(validation.officialSourceUrl(url), false);
  assert.equal(validation.isSource({ ...page.items[0], source_url: url }), false);
});

test("reject forged approval, corrupted metadata, duplicate rows and false empty pages", () => {
  for (const patch of [{ approval_status: "APPROVED" }, { sha256: "no" }, { size_bytes: 0 },
    { retrieved_on: "2026-02-30" }, { title: "<script>" }, { revision: true }, { year: "2026" }]) {
    assert.equal(validation.isSource({ ...page.items[0], ...patch }), false);
  }
  assert.equal(validation.isSourcePage({ ...page, items: [] }), false);
  assert.equal(validation.isSourcePage({ ...page, items: [page.items[0], page.items[0], page.items[0]] }), false);
  assert.equal(validation.isSourcePage({ ...page, kind: "ARKUSZ" }), false);
  assert.equal(validation.isSourceHistory({ ...history, source_id: "foreign-id" }), false);
});

test("GET contacts only local API and returns matched private contract", async () => {
  globalThis.fetch = async (url, options) => {
    assert.equal(url, "http://api:8000/cke/sources?q=&offset=0");
    assert.equal(options.method, "GET"); assert.equal(options.redirect, "error");
    assert.equal(options.headers["X-AgentAI-Internal"], "c".repeat(64)); assert.ok(options.signal);
    return reply(page);
  };
  const response = await GET(request());
  assert.equal(response.status, 200); assert.equal(response.headers.get("cache-control"), "no-store");
  assert.deepEqual(await response.json(), page);
});

test("bad query or foreign origin never calls API", async () => {
  let calls = 0; globalThis.fetch = async () => { calls++; return reply(page); };
  for (const query of ["?q=x&q=y", "?url=https://evil.example", "?offset=-1", "?offset=1001", "?offset=01",
    "?kind=BAD", "?year=2001", "?year=2026.5", "?q=" + "x".repeat(81), "?q=%3Cscript%3E", "?q=x%00y"]) {
    assert.equal((await GET(request(query))).status, 422);
  }
  assert.equal((await GET(request("", { origin: "https://evil.example" }))).status, 403);
  assert.equal((await GET(request("", { host: "evil.example:3000" }))).status, 403);
  assert.equal(calls, 0);
});

test("history checks id, query, service and exact requested document", async () => {
  globalThis.fetch = async (url) => { assert.equal(url, "http://api:8000/cke/sources/" + history.source_id); return reply(history); };
  assert.equal((await historyGET(request(), context())).status, 200);
  assert.equal((await historyGET(request(), context("../x"))).status, 404);
  assert.equal((await historyGET(request("?q=x"), context())).status, 400);
  globalThis.fetch = async () => reply({ ...history, source_id: "different-source" });
  assert.equal((await historyGET(request(), context())).status, 502);
});

for (const status of [403, 404, 500, 503]) test("upstream failure " + status + " is not an empty catalog or leaked diagnostics", async () => {
  globalThis.fetch = async () => reply({ secret: "PRIVATE DIAGNOSTICS" }, status);
  const response = await GET(request());
  assert.equal(response.status, status === 403 || status === 404 ? status : 503);
  assert.doesNotMatch(await response.text(), /PRIVATE|items/);
});

test("wrong service, different filters, huge or invalid replies and offline fail closed", async () => {
  for (const mock of [async () => Response.json(page), async () => reply({ ...page, q: "different" }),
    async () => reply({ padding: "x".repeat(1000001) }), async () => new Response("{bad"),
    async () => { throw Error("private diagnostics"); }]) {
    globalThis.fetch = mock;
    const response = await GET(request());
    assert.ok([502, 503].includes(response.status)); assert.doesNotMatch(await response.text(), /private diagnostics/);
  }
});

test("client verifies filters and history, failed read never invents records", async () => {
  globalThis.fetch = async () => reply(page); assert.deepEqual(await fetchSources(filters), page);
  globalThis.fetch = async () => reply({ ...page, offset: 10 }); await assert.rejects(fetchSources(filters));
  globalThis.fetch = async () => reply(history); assert.deepEqual(await fetchSourceHistory(history.source_id), history);
  globalThis.fetch = async () => reply({ ...history, source_id: "different-source" }); await assert.rejects(fetchSourceHistory(history.source_id));
  globalThis.fetch = async () => reply({}, 503); await assert.rejects(fetchSources(filters));
});

test("maximum supported history fits proxy response budget", async () => {
  const source = { ...page.items[0], title: "ą".repeat(180), description: "ą".repeat(500), tags: Array.from({ length: 10 }, (_, i) => String(i) + "ą".repeat(49)) };
  const versions = Array.from({ length: 100 }, (_, i) => ({ ...source, revision: 100 - i }));
  const data = { ...history, versions };
  assert.ok(validation.isSourceHistory(data));
  assert.ok(Buffer.byteLength(JSON.stringify(data), "utf8") < 1000000);
  globalThis.fetch = async () => reply(data);
  assert.equal((await historyGET(request(), context())).status, 200);
});

test("historical formulas and encoded official OKE links are supported", () => {
  for (const [year, formula] of [[2003,"2002"],[2015,"2015"],[2025,"2023"]]) {
    const record = {...page.items[0], year, formula, source_url:"https://www.oke.waw.pl/uploads/Materia%C5%82y/a.pdf"};
    assert.ok(validation.isSource(record));
    assert.equal(validation.parseSourceFilters(new URLSearchParams("year="+year)).year,year);
  }
  for (const url of ["https://oke.waw.pl.evil.example/a.pdf","https://oke.waw.pl/%252e%252e/a.pdf","https://oke.waw.pl/%0d.pdf","https://oke.waw.pl:443/a.pdf"]) assert.equal(validation.officialSourceUrl(url),false);
});
