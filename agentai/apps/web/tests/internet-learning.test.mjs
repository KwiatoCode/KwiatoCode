import test from "node:test";
import assert from "node:assert/strict";
import { loadStage5 } from "./load-stage5.mjs";
const { isSession, validLearningResponse, isGrant } = await loadStage5("src/lib/learning.ts");
const { allowedLearningPath } = await loadStage5("src/lib/server/learning-upstream.ts");
const id="aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee";
const row=()=>({id,version:1,status:"ACTIVE",number:1,total:5,created_at:"2026-09-18",ai_pending:null,ai_status:null,
  task:{skill:"linear",title:"Równanie",statement:"2x=4",answer_format:"Liczba",hints:[],answers:[],grade:"UNANSWERED",finished:false,solution:null},summary:[{skill:"linear",title:"Równanie",grade:"UNANSWERED",assisted:false,finished:false}]});
test("learning session refuses answer-key leakage and unknown extra fields",()=>{
  assert.equal(isSession(row()),true);
  for(const change of [{solution:"x=2"},{expected:["2"]},{parameters:{a:2}}]){const value=row();Object.assign(value.task,change);assert.equal(isSession(value),false);}
  const value=row();value.owner_id=id;assert.equal(isSession(value),false);
});
test("completed task may expose solution; malformed collections fail closed",()=>{
  const value=row();value.task.finished=true;value.task.solution="x=2";assert.equal(isSession(value),true);
  value.task.answers=Array(4).fill({text:"2",grade:"CORRECT"});assert.equal(isSession(value),false);
  assert.equal(isSession({...row(),ai_status:"FREE_RETRY"}),false);
});
test("proxy accepts only fixed tutoring routes and no arbitrary upstream paths",()=>{
  assert.equal(allowedLearningPath(`learning/sessions/${id}/actions`,"POST"),true);
  assert.equal(allowedLearningPath(`tutoring/students/${id}`,"PUT"),true);
  for(const path of ["../ai/live/trial","learning/sessions/../../students","learning/home?owner=1","https://evil.test","tutoring/students/all"])
    assert.equal(allowedLearningPath(path,"GET"),false);
  assert.equal(allowedLearningPath("tutoring/catalog","POST"),false);
});
test("dashboard must not imply complete matura coverage or forged progress",()=>{
  const value={skills:[{id:"linear",title:"Równanie"}],progress:{linear:{attempted:1,correct:1,independent:1}},sessions:[row()],ai_enabled:false,coverage:"PARTIAL_BASIC"};
  assert.equal(validLearningResponse("learning/home","GET",value),true);
  assert.equal(validLearningResponse("learning/home","GET",{...value,coverage:"FULL_BASIC"}),false);
  value.progress.linear.independent=2;assert.equal(validLearningResponse("learning/home","GET",value),false);
});
test("teacher grant validates budgets and rejects extra authority",()=>{
  const value={version:1,catalog_hash:"a".repeat(64),skills:["linear"],session_limit_grosz:50,month_limit_grosz:100};
  assert.equal(isGrant(value),true);
  assert.equal(isGrant({...value,month_limit_grosz:1}),false);
  assert.equal(isGrant({...value,role:"ADMIN"}),false);
});
