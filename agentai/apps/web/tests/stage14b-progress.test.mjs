import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, mkdtempSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { loadStage5 } from './load-stage5.mjs';
const { isSessionChange, isPlanProgress, isChangeReceipt, receiptMatches, progressCounts } = await loadStage5('src/lib/plan-progress-validate.ts');
const { GET, POST } = await loadStage5('src/app/api/study-plans/[id]/progress/route.ts');
const { fetchPlanProgress, changeSession, ProgressConflict } = await loadStage5('src/lib/plan-progress-client.ts');
const plan=JSON.parse(readFileSync('tests/fixtures/plan-data.json','utf8'));
const pending={request_id:'10000000-0000-4000-8000-000000000003',session_number:1,expected_revision:0,status:'DONE',confirmed:true};
const fresh={schema_version:'plan-progress-v1',plan_id:plan.id,student_id:plan.student_id,revision:0,
 sessions:plan.content.sessions.map(s=>({number:s.number,status:'PLANNED',revision:0,marked_at:null}))};
const time='2026-09-17T12:00:00Z';
const marked=structuredClone(fresh);marked.revision=1;marked.sessions[0]={number:1,status:'DONE',revision:1,marked_at:time};
const receipt={request_id:pending.request_id,session_number:1,status:'DONE',revision:1,recorded_at:time,progress:marked};
const ctx=()=>({params:Promise.resolve({id:plan.id})});
const path=`http://127.0.0.1:3000/api/study-plans/${plan.id}/progress`;
const post=(body=pending,headers={})=>new Request(path,{method:'POST',headers:{host:'127.0.0.1:3000',origin:'http://127.0.0.1:3000','content-type':'application/json',...headers},body:JSON.stringify(body)});
const get=(suffix='',headers={})=>new Request(path+suffix,{headers:{host:'127.0.0.1:3000',...headers}});
const reply=(data,status=200)=>Response.json(data,{status,headers:{'x-agentai-service':'agentai-api'}});
const temp=mkdtempSync(join(tmpdir(),'session-progress-'));writeFileSync(join(temp,'token'),'3'.repeat(64));
const oldEnv={...process.env},oldFetch=globalThis.fetch;
Object.assign(process.env,{AGENTAI_LOCAL_TUTOR_MODE:'1',AGENTAI_INTERNAL_TOKEN_FILE:join(temp,'token'),AGENTAI_CONTAINER_MODE:'1',AGENTAI_API_ORIGIN:'http://api:8000'});
test.after(()=>{globalThis.fetch=oldFetch;for(const k of Object.keys(process.env))if(!(k in oldEnv))delete process.env[k];Object.assign(process.env,oldEnv);rmSync(temp,{recursive:true});});
test('unmarked and marked snapshots use separate statuses; skipped is not done',()=>{
 assert.ok(isSessionChange(pending));assert.ok(isPlanProgress(fresh));assert.ok(isChangeReceipt(receipt));assert.ok(receiptMatches(receipt,plan.id,pending));
 assert.deepEqual(progressCounts(marked),{done:1,planned:marked.sessions.length-1,skipped:0});
 const p=structuredClone(marked);p.sessions[0].status='SKIPPED';assert.deepEqual(progressCounts(p),{done:0,planned:p.sessions.length-1,skipped:1});
});
for(const [field,value] of [['session_number',0],['session_number',true],['session_number',13],['status','READY'],['confirmed',1],['confirmed',false],['expected_revision',-1],['expected_revision',true],['expected_revision',2147483647],['owner_id','injected'],['marked_at',time]])test(`input rejects ${field}=${value}`,()=>assert.equal(isSessionChange({...pending,[field]:value}),false));
for(const [label,mutate] of [
 ['missing session',p=>p.sessions.pop()],['duplicate number',p=>p.sessions[1].number=1],['duplicate revision',p=>p.sessions[1]={...p.sessions[0],number:2}],
 ['false current revision',p=>p.revision=9],['future status',p=>p.sessions[0].status='APPROVED'],['missing timestamp',p=>p.sessions[0].marked_at=null],
 ['unmarked is done',p=>p.sessions[1].status='DONE'],['grade field',p=>p.score=100],['owner field',p=>p.owner='private']
])test(`snapshot rejects ${label}`,()=>{const p=structuredClone(marked);mutate(p);assert.equal(isPlanProgress(p),false);});
test('late replay may contain newer current state but must acknowledge original change',()=>{
 const r=structuredClone(receipt);r.progress.revision=2;r.progress.sessions[0]={number:1,status:'SKIPPED',revision:2,marked_at:'2026-09-18T12:00:00Z'};
 assert.ok(receiptMatches(r,plan.id,pending));r.revision=2;assert.equal(receiptMatches(r,plan.id,pending),false);
});
test('GET uses only exact API path, token, no-store and bounded timeout',async()=>{
 globalThis.fetch=async(url,o)=>{assert.equal(url,`http://api:8000/study-plans/${plan.id}/progress`);assert.equal(o.cache,'no-store');assert.equal(o.headers['X-AgentAI-Internal'],'3'.repeat(64));assert.ok(o.signal);return reply(fresh);};
 const r=await GET(get(),ctx());assert.equal(r.status,200);assert.equal(r.headers.get('cache-control'),'no-store');assert.deepEqual(await r.json(),fresh);
});
test('POST confirms exact id, revision, requested status and later snapshot',async()=>{
 globalThis.fetch=async(url,o)=>{assert.equal(o.method,'POST');assert.deepEqual(JSON.parse(o.body),pending);return reply(receipt,201);};
 const r=await POST(post(),ctx());assert.equal(r.status,201);assert.deepEqual(await r.json(),receipt);
});
test('query, bad id, CSRF, forged fields, oversized body and missing consent never contact API',async()=>{
 let n=0;globalThis.fetch=async()=>{n++;return reply(receipt,201);};
 assert.equal((await GET(get('?x=1'),ctx())).status,400);assert.equal((await GET(get(),{params:Promise.resolve({id:'bad'})})).status,404);
 assert.equal((await POST(post(pending,{origin:'https://evil.example'}),ctx())).status,403);
 assert.equal((await POST(post({...pending,confirmed:false}),ctx())).status,422);
 assert.equal((await POST(post({...pending,score:100}),ctx())).status,422);
 assert.equal((await POST(post({padding:'x'.repeat(2500)}),ctx())).status,400);assert.equal(n,0);
});
for(const status of [403,404,409,422,500,503])test(`upstream ${status} is a failure without leaked diagnostics`,async()=>{
 globalThis.fetch=async()=>reply({detail:'SECRET'},status);const r=await POST(post(),ctx());assert.equal(r.status,[403,404,409,422].includes(status)?status:503);assert.doesNotMatch(await r.text(),/SECRET/);
});
test('offline, invalid JSON, wrong service, wrong plan and inconsistent receipt fail closed',async()=>{
 for(const f of [async()=>{throw Error('offline');},async()=>reply({padding:'x'.repeat(17000)}),async()=>Response.json(receipt),
 async()=>reply({...receipt,request_id:crypto.randomUUID()},201),async()=>reply({...receipt,status:'SKIPPED'},201),
 async()=>reply({...receipt,progress:{...marked,plan_id:crypto.randomUUID()}},201)]){
  globalThis.fetch=f;assert.ok([502,503].includes((await POST(post(),ctx())).status));
 }
});
test('browser client rejects another student or incompatible plan length',async()=>{
 globalThis.fetch=async()=>reply({...marked,student_id:crypto.randomUUID()});await assert.rejects(fetchPlanProgress(plan));
 globalThis.fetch=async()=>reply({...marked,sessions:marked.sessions.slice(0,3)});await assert.rejects(fetchPlanProgress(plan));
 globalThis.fetch=async()=>reply(marked);assert.deepEqual(await fetchPlanProgress(plan),marked);
 globalThis.fetch=async()=>reply(receipt,201);assert.deepEqual(await changeSession(plan,pending),receipt);
 globalThis.fetch=async()=>reply({},409);await assert.rejects(changeSession(plan,pending),ProgressConflict);
});
test('UI writes explicit choices, not grades, handles uncertain retries and remounts for a different plan',()=>{
 const ui=readFileSync('src/components/study-plans/session-progress.tsx','utf8');
 const hook=readFileSync('src/components/study-plans/use-session-progress.ts','utf8');
 const card=readFileSync('src/components/study-plans/plan-card.tsx','utf8');
 assert.match(ui,/Pominięta sesja nie liczy się jako wykonana/);assert.match(ui,/nie oznacza opanowania umiejętności/);
 assert.match(hook,/pending\.current/);assert.match(hook,/expected_revision: data.revision/);assert.match(hook,/ProgressConflict/);
 assert.match(card,/<SessionProgress key=\{plan.id\}/);assert.doesNotMatch(ui+hook,/ai\/live|dangerouslySetInnerHTML/);
});
