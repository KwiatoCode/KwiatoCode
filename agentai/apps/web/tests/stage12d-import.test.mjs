import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync, mkdtempSync, writeFileSync, rmSync } from "node:fs";
import { join } from "node:path";
import { tmpdir } from "node:os";
import { loadStage5 } from "./load-stage5.mjs";
const { canImport, readImported } = await loadStage5("src/lib/ai-material.ts");
const { isMaterialCreate } = await loadStage5("src/lib/material-validate.ts");
const { isMockWorksheet } = await loadStage5("src/lib/generator-validate.ts");
const { POST } = await loadStage5("src/app/api/ai/live/trials/[id]/material/route.ts");
const sample = JSON.parse(readFileSync("tests/fixtures/ai-import-material.json","utf8"));
const call = JSON.parse(readFileSync("tests/fixtures/ai-import-call.json","utf8"));
const directory=mkdtempSync(join(tmpdir(),"agentai-import-"));
writeFileSync(join(directory,"token"),"4".repeat(64));
const oldFetch=globalThis.fetch, previous={...process.env};
Object.assign(process.env,{AGENTAI_LOCAL_TUTOR_MODE:"1",AGENTAI_INTERNAL_TOKEN_FILE:join(directory,"token"),
  AGENTAI_CONTAINER_MODE:"1",AGENTAI_API_ORIGIN:"http://api:8000"});
test.after(()=>{globalThis.fetch=oldFetch;for(const k of Object.keys(process.env)) if(!(k in previous))delete process.env[k];Object.assign(process.env,previous);rmSync(directory,{recursive:true});});
function request(body={confirmed:true},headers={},suffix="") {
  return new Request(`http://127.0.0.1:3000/api/ai/live/trials/${call.request_id}/material${suffix}`,{method:"POST",
    headers:{host:"127.0.0.1:3000",origin:"http://127.0.0.1:3000","content-type":"application/json",...headers},body:JSON.stringify(body)});
}
const route=(req=request(),id=call.request_id)=>POST(req,{params:Promise.resolve({id})});
const response=(body=sample,status=201)=>Response.json(body,{status,headers:{"x-agentai-service":"agentai-api"}});
test("real Python imported fixture passes generic material and matching-source checks",async()=>{
  assert.deepEqual(await readImported(sample,call.request_id),sample);
  assert.equal(canImport(call),true);
  assert.equal(isMockWorksheet(sample.content.worksheet),true);
  assert.equal(isMockWorksheet(sample.content.worksheet,sample.content.worksheet.parameters),false);
  assert.equal(isMaterialCreate({request_id:sample.id,title:sample.title,worksheet:sample.content.worksheet}),false);
});
for(const change of [{state:"PENDING"},{state:"UNKNOWN"},{state:"FAILED"},{state:"OVERRUN"},{error_code:"FAIL"},{result:null},
  {result:{...call.result,math_status:"REJECTED"}}])test(`import unavailable ${JSON.stringify(change)}`,()=>{
  assert.equal(canImport({...call,...change}),false);
});
test("source mismatch, altered report and fake provider fail closed",async()=>{
  await assert.rejects(readImported(sample,crypto.randomUUID()));
  for(const field of ["source_kind","source_refs","answer"]){
    const broken=structuredClone(sample);broken.content.worksheet.questions[0][field]=field==="source_refs"?[]:"bad";
    await assert.rejects(readImported(broken,call.request_id));
  }
  for(const provider of ["mock","openai",["ai-import"],null,0]){
    const broken=structuredClone(sample.content.worksheet);broken.provider=provider;
    assert.equal(isMockWorksheet(broken),false);
  }
});
for(const code of [200,201])test(`offline import proxy accepts ${code} only for matching record`,async()=>{
  const calls=[];
  globalThis.fetch=async(url,options)=>{calls.push(url);assert.equal(url,`http://api:8000/ai/live/trials/${call.request_id}/material`);
    assert.deepEqual(JSON.parse(options.body),{confirmed:true});assert.equal(options.headers["X-AgentAI-Internal"],"4".repeat(64));
    assert.equal(options.cache,"no-store");assert.equal(options.redirect,"error");assert.ok(options.signal);return response(sample,code);};
  const actual=await route();assert.equal(actual.status,code);assert.deepEqual(await actual.json(),sample);
  assert.equal(actual.headers.get("cache-control"),"no-store");assert.equal(calls.length,1);
});
test("missing consent, injected worksheet, query, wrong id, oversized and foreign request never fetch",async()=>{
  let count=0;globalThis.fetch=async()=>{count++;throw Error("must not fetch");};
  for(const body of [{},{confirmed:false},{confirmed:1},{confirmed:"true"},{confirmed:true,worksheet:sample.content.worksheet}]){
    const reply=await route(request(body));assert.ok([400,422].includes(reply.status));
  }
  assert.equal((await route(request({confirmed:true},{origin:"https://evil.example"}))).status,403);
  assert.equal((await route(request({confirmed:true},{},"?model=x"))).status,400);
  assert.equal((await route(request(),"../secrets")).status,404);
  assert.equal((await route(request({confirmed:true,padding:"x".repeat(1024)}))).status,400);
  assert.equal(count,0);
});
for(const code of [400,403,404,409,422,500])test(`upstream ${code} not disguised as saved material`,async()=>{
  globalThis.fetch=async()=>response({detail:"SECRET"},code);const actual=await route();
  assert.equal(actual.status,code===500?503:code);assert.doesNotMatch(await actual.text(),/SECRET|source_refs/);
});
test("offline upstream and wrong identity never produce a material",async()=>{
  globalThis.fetch=async()=>{throw Error("offline");};assert.equal((await route()).status,503);
  globalThis.fetch=async()=>Response.json(sample);assert.equal((await route()).status,502);
  globalThis.fetch=async()=>response({...sample,status:"READY"});assert.ok((await route()).status>=500);
});
test("UI offers no automatic import or paid retry and preserves imported source labels",()=>{
  const ui=readFileSync("src/components/ai/import-trial.tsx","utf8");
  assert.match(ui,/onClick={save}/);assert.match(ui,/disabled={busy \|\| !eligible}/);assert.doesNotMatch(ui,/useEffect|confirm_paid/);
  const view=readFileSync("src/components/generator/worksheet-preview.tsx","utf8");assert.match(view,/RÓWNANIE Z AI/);assert.match(view,/bez seeda/);
  const detail=readFileSync("src/components/materials/material-detail.tsx","utf8");assert.match(detail,/edycja importowanych materiałów jest zablokowana/);
});
