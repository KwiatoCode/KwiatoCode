import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync,mkdtempSync,writeFileSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";import {join} from "node:path";
import {loadStage5} from "./load-stage5.mjs";
const {GET}=await loadStage5("src/app/api/ai/live/status/route.ts");
const {POST}=await loadStage5("src/app/api/ai/live/trial/route.ts");
const sample=JSON.parse(readFileSync("tests/fixtures/ai-live-status.json","utf8"));
const dir=mkdtempSync(join(tmpdir(),"live-test-"));writeFileSync(join(dir,"token"),"5".repeat(64));
const fetchOriginal=globalThis.fetch;const saved={...process.env};
Object.assign(process.env,{AGENTAI_LOCAL_TUTOR_MODE:"1",AGENTAI_CONTAINER_MODE:"1",AGENTAI_API_ORIGIN:"http://api:8000",AGENTAI_INTERNAL_TOKEN_FILE:join(dir,"token")});
const data={request_id:"55555555-5555-4555-8555-555555555555",difficulty:"P1",policy_hash:"a".repeat(64),confirm_paid:true};
const req=(body,extra={})=>new Request("http://127.0.0.1:3000/api/ai/live/"+(body?"trial":"status"),
 {method:body?"POST":"GET",headers:{Host:"127.0.0.1:3000",Origin:"http://127.0.0.1:3000","Content-Type":"application/json",...extra},body:body?JSON.stringify(body):undefined});
const reply=(data,status=200)=>Response.json(data,{status,headers:{"x-agentai-service":"agentai-api"}});
test.after(()=>{globalThis.fetch=fetchOriginal;for(const key of Object.keys(process.env))if(!(key in saved))delete process.env[key];Object.assign(process.env,saved);rmSync(dir,{recursive:true});});
test("free GET only reaches local backend",async()=>{
 globalThis.fetch=async(url,options)=>{assert.equal(url,"http://api:8000/ai/live/status");assert.equal(options.method,"GET");assert.equal(options.redirect,"error");return reply(sample);};
 const response=await GET(req());assert.equal(response.status,200);assert.deepEqual(await response.json(),sample);
});
test("write gate rejects consent, cross-origin and secret before backend",async()=>{
 globalThis.fetch=()=>{throw new Error("Must not send");};
 assert.equal((await POST(req({...data,confirm_paid:false}))).status,422);
 assert.equal((await POST(req(data,{Origin:"https://evil.example"}))).status,403);
 assert.equal((await POST(req({...data,api_key:"SECRET"}))).status,422);
});
for(const status of [403,409,422,429,500])test(`failed upstream ${status} never exposes details`,async()=>{
 globalThis.fetch=async()=>reply({detail:"sk-SECRET"},status);const response=await POST(req(data));
 assert.equal(response.status,status===500?503:status);assert.doesNotMatch(await response.text(),/sk-SECRET/);
});
test("pending outcome returned without second fetch",async()=>{
 const call={request_id:data.request_id,model:"test-model",difficulty:"P1",state:"PENDING",created_at:"2026-09-17T00:00:00Z",reserved_grosz:4,counted_grosz:4,input_tokens:null,output_tokens:null,error_code:null,result:null};
 let calls=0;globalThis.fetch=async(url,options)=>{calls++;assert.equal(url,"http://api:8000/ai/live/trial");assert.deepEqual(JSON.parse(options.body),data);return reply(call);};
 assert.equal((await POST(req(data))).status,200);assert.equal(calls,1);
});
test("offline is 503; forged status is 502; no mock fallback",async()=>{
 globalThis.fetch=async()=>{throw new Error("offline");};assert.equal((await GET(req())).status,503);
 globalThis.fetch=async()=>reply({...sample,api_key:"SECRET"});assert.equal((await GET(req())).status,502);
});
