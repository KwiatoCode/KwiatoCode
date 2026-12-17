import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync, mkdtempSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { loadStage5 } from "./load-stage5.mjs";
const { isAssessmentCreate } = await loadStage5("src/lib/assessment-input.ts");
const { isAssessment, isAssessmentPage } = await loadStage5("src/lib/assessment-validate.ts");
const { GET, POST } = await loadStage5("src/app/api/assessments/route.ts");
const read = (name) => JSON.parse(readFileSync(`tests/fixtures/assessment-${name}.json`,"utf8"));
const input = read("request"), output = read("result"), page = read("page");
const directory = mkdtempSync(join(tmpdir(),"agentai-assessment-"));
writeFileSync(join(directory,"token"),"3".repeat(64));
const previous = {...process.env}, oldFetch = globalThis.fetch;
Object.assign(process.env,{AGENTAI_LOCAL_TUTOR_MODE:"1",AGENTAI_INTERNAL_TOKEN_FILE:join(directory,"token"),AGENTAI_CONTAINER_MODE:"1",AGENTAI_API_ORIGIN:"http://api:8000"});
test.after(()=>{globalThis.fetch=oldFetch;for(const k of Object.keys(process.env)) if(!(k in previous))delete process.env[k];Object.assign(process.env,previous);rmSync(directory,{recursive:true});});
const headers={host:"127.0.0.1:3000",origin:"http://127.0.0.1:3000","content-type":"application/json"};
const post=(body=input,extra={})=>new Request("http://127.0.0.1:3000/api/assessments",{method:"POST",headers:{...headers,...extra},body:JSON.stringify(body)});
const get=(query=`material_id=${input.material_id}&offset=0`)=>new Request(`http://127.0.0.1:3000/api/assessments?${query}`,{headers});
const response=(data=output,status=201)=>Response.json(data,{status,headers:{"x-agentai-service":"agentai-api"}});
test("real Python assessment fixtures pass strict JS transport checks",()=>{
 assert.equal(isAssessmentCreate(input),true);assert.equal(isAssessment(output),true);assert.equal(isAssessmentPage(page),true);
});
for(const [key,value] of [["confirmed",1],["confirmed",false],["student_id","../secret"],["expected_hash","bad"],["answers",[]],["report",{}]])test(`reject input ${key}=${JSON.stringify(value)}`,()=>{
 assert.equal(isAssessmentCreate({...input,[key]:value}),false);
});
for(const [key,value] of [["seconds",-1],["seconds",true],["answer","x".repeat(301)],["answer","a\nb"],["assistance","constructor"],["error_kind","toString"]])test(`reject answer ${key}`,()=>{
 const bad=structuredClone(input);bad.answers[0][key]=value;assert.equal(isAssessmentCreate(bad),false);
});
test("false counters, forged identities, unknown status and duplicate answers fail closed",()=>{
 for(const key of ["correct","incorrect","total","independent_correct"]){const bad=structuredClone(output);bad.report.skills[0][key]=10;assert.equal(isAssessment(bad),false);}
 for(const key of ["owner_id","prediction"]){assert.equal(isAssessment({...output,[key]:"bad"}),false);}
 const bad=structuredClone(output);bad.report.items[0].grade="VERIFIED";assert.equal(isAssessment(bad),false);
 assert.equal(isAssessmentPage({...page,items:[output,output],total:2}),false);
});
for(const status of [200,201])test(`write ${status} is accepted only for matching request`,async()=>{
 let count=0;globalThis.fetch=async(url,options)=>{count++;assert.equal(url,"http://api:8000/assessments");assert.equal(options.headers["X-AgentAI-Internal"],"3".repeat(64));assert.deepEqual(JSON.parse(options.body),input);assert.equal(options.cache,"no-store");assert.ok(options.signal);return response(output,status);};
 const actual=await POST(post());assert.equal(actual.status,status);assert.deepEqual(await actual.json(),output);assert.equal(count,1);
});
test("history matches requested material and is never a fabricated empty list",async()=>{
 globalThis.fetch=async(url)=>{assert.equal(url,`http://api:8000/assessments?material_id=${input.material_id}&offset=0`);return response(page,200);};
 assert.deepEqual(await (await GET(get())).json(),page);
 globalThis.fetch=async()=>response({...page,items:[{...output,material_id:crypto.randomUUID()}]},200);
 assert.equal((await GET(get())).status,502);
 globalThis.fetch=async()=>{throw Error("offline");};assert.equal((await GET(get())).status,503);
});
test("bad origin, injected report, wrong query and oversized body never reach API",async()=>{
 let calls=0;globalThis.fetch=async()=>{calls++;throw Error("must not fetch");};
 assert.equal((await POST(post(input,{origin:"https://evil.example"}))).status,403);
 assert.equal((await POST(post({...input,report:output.report}))).status,422);
 assert.equal((await POST(post({...input,padding:"x".repeat(65000)}))).status,400);
 assert.equal((await GET(get(`material_id=${input.material_id}&offset=0&offset=1`))).status,400);
 assert.equal((await GET(get(`material_id=${input.material_id}&owner=evil`))).status,400);
 assert.equal((await GET(get("material_id=wrong"))).status,422);assert.equal(calls,0);
});
for(const status of [403,404,409,422,500])test(`upstream ${status} does not leak data or claim saved`,async()=>{
 globalThis.fetch=async()=>response({detail:"SECRET"},status);
 const actual=await POST(post());assert.equal(actual.status,status===500?503:status);assert.doesNotMatch(await actual.text(),/SECRET|report/);
});
test("wrong service and mismatched echo cannot confirm a save",async()=>{
 globalThis.fetch=async()=>Response.json(output,{status:201});assert.equal((await POST(post())).status,502);
 const bad=structuredClone(output);bad.report.items[0].answer="999";
 globalThis.fetch=async()=>response(bad);assert.equal((await POST(post())).status,502);
});
test("UI is tutor-only, explicit save, no model endpoint or automatic write",()=>{
 const form=readFileSync("src/components/assessments/assessment-form.tsx","utf8");
 assert.match(form,/onSubmit/);assert.match(form,/confirmed && student/);assert.match(form,/pending.current/);assert.doesNotMatch(form,/useEffect|ai\/live|localStorage/);
 const result=readFileSync("src/components/assessments/assessment-result.tsx","utf8");
 assert.match(result,/nie prognoza matury/);assert.match(result,/nie oceniamy rozumowania/);assert.doesNotMatch(result,/dangerouslySetInnerHTML/);
});
