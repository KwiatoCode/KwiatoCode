import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync, mkdtempSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { randomUUID } from "node:crypto";
import { loadStage5 } from "./load-stage5.mjs";
const { GET: assessments } = await loadStage5("src/app/api/assessments/route.ts");
const { GET: progress } = await loadStage5("src/app/api/students/[id]/progress/route.ts");
const { GET: catalogueGet } = await loadStage5("src/app/api/generation/catalogue/route.ts");
const { summarizeProgress } = await loadStage5("src/lib/progress-summary.ts");
const { isWorksheet } = await loadStage5("src/lib/generator-validate.ts");
const worksheet = JSON.parse(readFileSync("tests/fixtures/curriculum-worksheet.json", "utf8"));
const empty = JSON.parse(readFileSync("tests/fixtures/progress-empty.json", "utf8"));
const studentId = empty.student.id, materialId = randomUUID();
const directory = mkdtempSync(join(tmpdir(), "agentai-curriculum-proxy-"));
writeFileSync(join(directory, "token"), "5".repeat(64));
const previous = { ...process.env }, previousFetch = globalThis.fetch;
Object.assign(process.env, { AGENTAI_LOCAL_TUTOR_MODE: "1", AGENTAI_INTERNAL_TOKEN_FILE: join(directory, "token"),
  AGENTAI_CONTAINER_MODE: "1", AGENTAI_API_ORIGIN: "http://api:8000" });
test.after(() => {
  globalThis.fetch = previousFetch;
  for (const key of Object.keys(process.env)) if (!(key in previous)) delete process.env[key];
  Object.assign(process.env, previous); rmSync(directory, { recursive: true });
});
const headers = { host: "127.0.0.1:3000" };
const request = path => new Request("http://127.0.0.1:3000" + path, { headers });
const reply = data => Response.json(data, { headers: { "x-agentai-service": "agentai-api" } });
const answers = worksheet.questions.map(q => ({ question_id:q.id, number:q.number, statement:q.statement, expected_answer:q.answer, skill_id:q.skill_ids[0],
  answer:"🧮".repeat(300), assistance:"UNKNOWN", seconds:0, error_kind:"UNKNOWN", grade:"UNRECOGNIZED" }));
const skillIds = [...new Set(answers.map(answer => answer.skill_id))].sort();
const skills = skillIds.map(skill_id => {
  const total = answers.filter(answer => answer.skill_id === skill_id).length;
  return { skill_id, total, correct:0, incorrect:0, unanswered:0, unrecognized:total, independent_correct:0 };
});
const records = Array.from({length:50},()=>({id:randomUUID(), student_id:studentId, material_id:materialId, created_at:empty.generated_at,
  material_title:"Syntetyczny zestaw 30 zadań", student_pseudonym:empty.student.pseudonym,
  report:{evaluator_version:"curriculum-answers-v1",items:answers,skills}}));
test("actual Python worksheet accepts a complete page of ten thirty-task assessments beyond the former 192 KB cap", async () => {
  assert.equal(isWorksheet(worksheet), true); assert.equal(worksheet.questions.length,30);
  const page = {items:records.slice(0,10),total:50,offset:0,limit:10};
  const size = Buffer.byteLength(JSON.stringify(page)); assert(size>192000 && size<3*1024*1024);
  globalThis.fetch = async (url, options) => {
    assert.equal(url,`http://api:8000/assessments?material_id=${materialId}&offset=0`);
    assert.equal(options.headers["X-AgentAI-Internal"],"5".repeat(64)); return reply(page);
  };
  const response = await assessments(request(`/api/assessments?material_id=${materialId}&offset=0`));
  assert.equal(response.status,200); assert.deepEqual(await response.json(),page);
});
test("fifty thirty-task histories preserve full UTF-8 answers above the former 2 MB cap", async () => {
  const data = {...empty,assessments:records,has_older_records:true,skills:summarizeProgress(records)};
  const size = Buffer.byteLength(JSON.stringify(data)); assert(size>2000000 && size<12*1024*1024);
  globalThis.fetch = async url => { assert.equal(url,`http://api:8000/students/${studentId}/progress`); return reply(data); };
  const response = await progress(request(`/api/students/${studentId}/progress`),{params:Promise.resolve({id:studentId})});
  assert.equal(response.status,200);
  const result=await response.json();
  assert.equal(result.assessments.length,50);
  assert.equal(result.skills.reduce((sum,skill)=>sum+skill.total,0),1500);
  assert.equal(result.assessments[49].report.items[29].answer,"🧮".repeat(300));
});
test("new history caps remain enforced and never return fabricated data", async () => {
  globalThis.fetch = async () => reply({padding:"x".repeat(3*1024*1024+1)});
  assert.equal((await assessments(request(`/api/assessments?material_id=${materialId}&offset=0`))).status,503);
  globalThis.fetch = async () => reply({padding:"x".repeat(12*1024*1024+1)});
  assert.equal((await progress(request(`/api/students/${studentId}/progress`),{params:Promise.resolve({id:studentId})})).status,503);
});
test("catalogue proxy authenticates the service and rejects cross-site, malformed or private fields", async () => {
  const catalogue={version:"curriculum-v1",areas:[{id:"I",title:"Liczby rzeczywiste"}],skills:[{id:"percent",area_id:"I",title:"Procenty",max_count:30}],scope:"BASIC_TOPICS",limitations:["Wersjonowany zakres."]};
  let calls=0;
  globalThis.fetch=async (url,options)=>{calls++;assert.equal(url,"http://api:8000/generation/catalogue");assert.equal(options.headers["X-AgentAI-Internal"],"5".repeat(64));return reply(catalogue);};
  assert.deepEqual(await (await catalogueGet(request("/api/generation/catalogue"))).json(),catalogue);
  const blocked=new Request("http://127.0.0.1:3000/api/generation/catalogue",{headers:{...headers,"sec-fetch-site":"cross-site"}});
  assert.equal((await catalogueGet(blocked)).status,403); assert.equal(calls,1);
  assert.equal((await catalogueGet(request("/api/generation/catalogue?owner=other"))).status,400); assert.equal(calls,1);
  globalThis.fetch=async()=>reply({...catalogue,private:"hidden"});
  const invalid=await catalogueGet(request("/api/generation/catalogue"));
  assert.equal(invalid.status,502);assert.doesNotMatch(await invalid.text(),/hidden/);
});
