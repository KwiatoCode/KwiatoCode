import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, mkdtempSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { loadStage5 } from './load-stage5.mjs';
const { isPlan, isPlanPage, isPlanCreate } = await loadStage5('src/lib/study-plan-validate.ts');
const { addDays, calendarDate, sessionsFor } = await loadStage5('src/lib/study-plan-rules.ts');
const { GET, POST } = await loadStage5('src/app/api/study-plans/route.ts');
const data = JSON.parse(readFileSync('tests/fixtures/plan-data.json','utf8'));
const empty = JSON.parse(readFileSync('tests/fixtures/plan-empty.json','utf8'));
const payload = { ...data.content.parameters, request_id:data.id, student_id:data.student_id, confirmed:true };
const listing={items:[data],total:1,offset:0,limit:10};
const temp=mkdtempSync(join(tmpdir(),'plans-')); writeFileSync(join(temp,'token'),'3'.repeat(64));
const oldEnv={...process.env}, oldFetch=globalThis.fetch;
Object.assign(process.env,{AGENTAI_LOCAL_TUTOR_MODE:'1',AGENTAI_INTERNAL_TOKEN_FILE:join(temp,'token'),AGENTAI_CONTAINER_MODE:'1',AGENTAI_API_ORIGIN:'http://api:8000'});
test.after(()=>{globalThis.fetch=oldFetch;for(const k of Object.keys(process.env))if(!(k in oldEnv))delete process.env[k];Object.assign(process.env,oldEnv);rmSync(temp,{recursive:true});});
const req=(body=payload,headers={})=>new Request('http://127.0.0.1:3000/api/study-plans',{method:'POST',headers:{host:'127.0.0.1:3000',origin:'http://127.0.0.1:3000','content-type':'application/json',...headers},body:JSON.stringify(body)});
const get=(query=`?student_id=${data.student_id}`,headers={})=>new Request(`http://127.0.0.1:3000/api/study-plans${query}`,{headers:{host:'127.0.0.1:3000',...headers}});
const reply=(value,status=200)=>Response.json(value,{status,headers:{'x-agentai-service':'agentai-api'}});
test('real Python plans pass JS; missing evidence remains CHECK',()=>{
 assert.equal(isPlan(data),true);assert.equal(isPlan(empty),true);assert.equal(isPlanCreate(payload),true);assert.equal(isPlanPage(listing),true);
 assert.equal(empty.content.basis.assessment_ids.length,0);assert.ok(empty.content.sessions.every(s=>s.activity==='CHECK'));
});
for(const [key,value] of [['weeks',0],['weeks',5],['weeks',true],['minutes_per_week',181],['minutes_per_week',14],['start_date','2026-02-30'],['start_date',0],['confirmed',1],['confirmed',false],['owner','secret']])test(`invalid ${key}=${value}`,()=>assert.equal(isPlanCreate({...payload,[key]:value}),false));
test('calendar arithmetic handles leap year and DST as dates, not 24h local-time offsets',()=>{
 assert.equal(calendarDate('2028-02-29'),true);assert.equal(calendarDate('2027-02-29'),false);
 assert.equal(addDays('2028-02-28',2),'2028-03-01');assert.equal(addDays('2026-10-24',2),'2026-10-26');
});
test('1992 date/budget/week combinations satisfy limits and stay within weeks',()=>{
 for(const start of ['2028-02-28','2026-03-28','2026-10-24']) for(let weeks=1;weeks<=4;weeks++)for(let minutes=15;minutes<=180;minutes++){
  const sessions=sessionsFor({start_date:start,weeks,minutes_per_week:minutes},data.content.basis.skills);
  assert.equal(sessions.length,weeks*3);
  for(let w=1;w<=weeks;w++){const s=sessions.filter(s=>s.week===w);assert.equal(s.reduce((sum,s)=>sum+s.minutes,0),minutes);assert.ok(s.every(s=>s.minutes>=5&&s.minutes<=60));}
 }
});
for(const [label,change] of [
 ['changed minutes',x=>x.content.sessions[0].minutes++],['changed activity',x=>x.content.sessions[0].activity='REVIEW'],
 ['extra session',x=>x.content.sessions.push(x.content.sessions[0])],['changed date',x=>x.content.sessions[0].date='2027-01-01'],
 ['false total',x=>x.content.basis.skills[1].total++],['unknown version',x=>x.content.algorithm_version='v2'],
 ['false older flag',x=>x.content.basis.has_older_records=true],['duplicate IDs',x=>x.content.basis.assessment_ids.push(x.content.basis.assessment_ids[0])],
 ['model output',x=>x.content.ai='secret'],['private owner',x=>x.owner='secret'],['missing skill',x=>x.content.basis.skills.pop()]])test(label+' rejected',()=>{const bad=structuredClone(data);change(bad);assert.equal(isPlan(bad),false);});
test('plan history rejects duplicate rows, bad count and extra fields',()=>{
 assert.equal(isPlanPage({...listing,items:[data,data],total:2}),false);assert.equal(isPlanPage({...listing,total:2}),false);assert.equal(isPlanPage({...listing,owner:'secret'}),false);
});
test('POST writes only to internal API with bounded timeout; stable ID passes through',async()=>{
 globalThis.fetch=async(url,opts)=>{assert.equal(url,'http://api:8000/study-plans');assert.equal(opts.method,'POST');assert.equal(opts.headers['X-AgentAI-Internal'],'3'.repeat(64));assert.ok(opts.signal);assert.deepEqual(JSON.parse(opts.body),payload);return reply(data,201);};
 const response=await POST(req());assert.equal(response.status,201);assert.equal(response.headers.get('cache-control'),'no-store');assert.deepEqual(await response.json(),data);
});
test('GET requires matching student and page; no fabricated empty history',async()=>{
 globalThis.fetch=async(url,opts)=>{assert.equal(url,`http://api:8000/study-plans?student_id=${data.student_id}&offset=0`);assert.equal(opts.cache,'no-store');return reply(listing);};
 assert.equal((await GET(get())).status,200);
 globalThis.fetch=async()=>reply({...listing,items:[{...data,student_id:crypto.randomUUID()}]});assert.equal((await GET(get())).status,502);
});
test('foreign request, bad date, extra query and oversized body never contact API',async()=>{
 let calls=0;globalThis.fetch=async()=>{calls++;return reply(data);};
 assert.equal((await POST(req(payload,{origin:'https://evil.example'}))).status,403);
 assert.equal((await POST(req({...payload,start_date:'2026-02-30'}))).status,422);
 assert.equal((await POST(req({padding:'x'.repeat(3001)}))).status,400);
 assert.equal((await GET(get(`?student_id=${data.student_id}&owner=evil`))).status,400);assert.equal(calls,0);
});
for(const status of [403,404,409,422,500,503])test(`upstream ${status} is not success and leaks no diagnostics`,async()=>{
 globalThis.fetch=async()=>reply({detail:'SECRET'},status);const r=await POST(req());assert.equal(r.status,[403,404,409,422].includes(status)?status:503);assert.doesNotMatch(await r.text(),/SECRET/);
});
test('wrong confirmation, network failure, oversized result and wrong service fail closed',async()=>{
 for(const f of [async()=>reply({...data,id:crypto.randomUUID()},201),async()=>{throw Error('offline');},async()=>reply({padding:'x'.repeat(150001)}),async()=>Response.json(data)]){
  globalThis.fetch=f;assert.ok([502,503].includes((await POST(req())).status));
 }
});
test('UI is explicit about snapshot, scope and unresolved retry',()=>{
 const form=readFileSync('src/components/study-plans/plan-form.tsx','utf8'),card=readFileSync('src/components/study-plans/plan-card.tsx','utf8');
 assert.match(form,/pending\.current/);assert.match(form,/nie pełny plan do matury/);assert.match(form,/Po F5 najpierw sprawdź historię/);
 assert.match(card,/Nowe oceny nie zmieniają tego zapisu/);assert.match(card,/Starsze oceny istnieją/);assert.doesNotMatch(form+card,/ai\/live|dangerouslySetInnerHTML/);
});
