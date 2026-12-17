import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { loadStage5 } from "./load-stage5.mjs";
const { renderDocx, docxMime } = await loadStage5("src/lib/editions/docx.ts");
const { docxDocument } = await loadStage5("src/lib/server/docx-document.ts");
const student = JSON.parse(readFileSync("tests/fixtures/edition-student.json", "utf8"));
const teacher = JSON.parse(readFileSync("tests/fixtures/edition-teacher.json", "utf8"));
function parts(bytes) {
  const data = Buffer.from(bytes), result = new Map(); let position = 0;
  while (data.readUInt32LE(position) === 0x04034b50) {
    assert.equal(data.readUInt16LE(position + 8), 0);
    const size = data.readUInt32LE(position + 18), length = data.readUInt16LE(position + 26), extra = data.readUInt16LE(position + 28);
    const name = data.subarray(position + 30, position + 30 + length).toString();
    const start = position + 30 + length + extra;
    assert(!result.has(name)); result.set(name, data.subarray(start, start + size).toString()); position = start + size;
  }
  assert.equal(data.readUInt32LE(position), 0x02014b50);
  assert.equal(data.readUInt32LE(data.length - 22), 0x06054b50);
  assert.equal(data.readUInt16LE(data.length - 12), result.size);
  return result;
}
for (const [audience, fixture] of [["student", student], ["teacher", teacher]]) {
  test(`DOCX ${audience}: bounded deterministic package with A4, styles and no external parts`, () => {
    const data = renderDocx(fixture, fixture.id, audience);
    assert.deepEqual(data, renderDocx(fixture, fixture.id, audience));
    assert(data.length > 1000 && data.length < 1_000_000);
    const files = parts(data);
    assert.deepEqual([...files.keys()].sort(), ["[Content_Types].xml", "_rels/.rels", "word/document.xml", "word/_rels/document.xml.rels", "word/styles.xml", "word/footer1.xml"].sort());
    const document = files.get("word/document.xml");
    assert.match(document, /w:w="11906" w:h="16838"/); assert.match(document, /Rozwiąż równanie/);
    assert.match(files.get("word/styles.xml"), /w:styleId="Title"/);
    for (const value of files.values()) assert.doesNotMatch(value, /TargetMode|vbaProject|altChunk|attachedTemplate|DDE|INCLUDETEXT|INCLUDEPICTURE/);
    if (audience === "student") {
      assert.doesNotMatch(document, /x = 10|Zażółć|Poprawne wyznaczenie|Podziel obie|solution_steps|verification_spec|seed/);
      assert.match(document, /Miejsce na obliczenia/);
    } else { assert.match(document, /x = 10/); assert.match(document, /Zażółć/); assert.match(document, /Propozycja punktacji/); }
  });
}
test("teacher free text cannot inject XML, relationships or fields", () => {
  const value = structuredClone(teacher); value.title = '<w:fldSimple w:instr="DDE evil">&';
  const doc = parts(renderDocx(value, value.id, "teacher")).get("word/document.xml");
  assert.match(doc, /&lt;w:fldSimple/); assert.doesNotMatch(doc, /<w:fldSimple/);
});
test("invalid XML characters and cross-audience payloads fail closed", () => {
  for (const title of ["bad\u0000title", "bad\ud800title", "bad\ufffetitle"]) {
    assert.throws(() => renderDocx({ ...teacher, title }, teacher.id, "teacher"));
  }
  for (const value of [teacher, { ...student, questions: teacher.questions }, { ...student, answer: "private" }]) {
    assert.throws(() => renderDocx(value, student.id, "student"));
  }
});
test("ten maximum-sized questions remain bounded", () => {
  const value = structuredClone(teacher);
  value.questions = Array.from({length:10}, (_, i) => ({ ...value.questions[0], number:i+1,
    statement:"Ż".repeat(500), answer:"ą".repeat(150), solution_steps:Array(5).fill("ł".repeat(250)),
    scoring_rubric:[{points:2, criterion:"ę".repeat(250)}] })); value.total_points=20;
  assert(renderDocx(value,value.id,"teacher").length < 1_000_000);
});
const dir = mkdtempSync(join(tmpdir(), "docx-test-")), previous = { ...process.env }, savedFetch = globalThis.fetch;
writeFileSync(join(dir,"token"),"3".repeat(64));
Object.assign(process.env,{AGENTAI_LOCAL_TUTOR_MODE:"1",AGENTAI_INTERNAL_TOKEN_FILE:join(dir,"token"),AGENTAI_CONTAINER_MODE:"1",AGENTAI_API_ORIGIN:"http://api:8000"});
test.after(() => { globalThis.fetch=savedFetch; Object.keys(process.env).filter(k=>!(k in previous)).forEach(k=>delete process.env[k]); Object.assign(process.env,previous); rmSync(dir,{recursive:true}); });
const reply = (data, status=200) => Response.json(data,{status,headers:{"x-agentai-service":"agentai-api"}});
const call = (audience="student", query="", headers={}, id=student.id) => docxDocument(new Request(`http://127.0.0.1:3000/materialy/${id}/uczen/docx${query}`,{headers:{host:"127.0.0.1:3000",...headers}}),id,audience);
for (const audience of ["student","teacher"]) test(`DOCX HTTP ${audience} requests only the correct projection`,async()=>{
  globalThis.fetch=async(url,options)=>{assert.equal(url,`http://api:8000/materials/${student.id}/editions/${audience}`); assert.equal(options.cache,"no-store"); return reply(audience==="student"?student:teacher);};
  const response=await call(audience); assert.equal(response.status,200); assert.equal(response.headers.get("content-type"),docxMime);
  assert.equal(response.headers.get("cache-control"),"no-store"); assert.match(response.headers.get("content-disposition"),/^attachment;.*\.docx"$/);
  assert(parts(new Uint8Array(await response.arrayBuffer())).has("word/document.xml"));
});
test("DOCX invalid origins, IDs and query options never fetch",async()=>{
  globalThis.fetch=async()=>{throw Error("must not fetch");};
  assert.equal((await call("student","",{"sec-fetch-site":"cross-site"})).status,403);
  assert.equal((await call("student","",{},"invalid")).status,404);
  for(const query of ["?audience=teacher","?download=1","?url=https://example.com"]) assert.equal((await call("student",query)).status,400);
});
for(const status of [403,404,409,500]) test(`DOCX upstream ${status}: no attachment or diagnostics`,async()=>{
  globalThis.fetch=async()=>reply({private:"DO_NOT_ECHO"},status);
  const response=await call(); assert.equal(response.status,status===500?503:status);
  assert.equal(response.headers.get("content-disposition"),null); assert.doesNotMatch(await response.text(),/DO_NOT_ECHO/);
});
test("DOCX corrupted projections and network failure do not yield a download",async()=>{
  for(const value of [teacher,{...student,extra:"secret"}]) {globalThis.fetch=async()=>reply(value); assert.equal((await call()).status,502);}
  globalThis.fetch=async()=>{throw Error("private");}; assert.equal((await call()).status,503);
});
