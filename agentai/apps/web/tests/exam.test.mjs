import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { randomUUID } from "node:crypto";
import { loadStage5 } from "./load-stage5.mjs";
const { isWorksheet, isExamGenerationRequest } = await loadStage5("src/lib/generator-validate.ts");
const { examSkillId, isExamQuestion } = await loadStage5("src/lib/exam-validate.ts");
const { isExamCatalogue, isGeneratorCatalogue } = await loadStage5("src/lib/generator-catalogue.ts");
const { examSkillLabels } = await loadStage5("src/lib/generator-contract.ts");
const { contentHash } = await loadStage5("src/lib/validation-hash.ts");
const { isMathReport } = await loadStage5("src/lib/validation-validate.ts");
const { isMaterialCreate, readMaterial } = await loadStage5("src/lib/material-validate.ts");
const { approvalHash } = await loadStage5("src/lib/approval-validate.ts");
const { removeQuestion, replaceQuestion } = await loadStage5("src/lib/editor-operations.ts");
const { isAssessment } = await loadStage5("src/lib/assessment-validate.ts");
const { isProgress } = await loadStage5("src/lib/progress-validate.ts");
const { summarizeProgress } = await loadStage5("src/lib/progress-summary.ts");
const firstSkill = Object.keys(examSkillLabels)[0].slice(5);
const parameters = { topic:"EXAM_MATHEMATICS",kind:"WORKSHEET",difficulty:"P1",count:3,duration_minutes:45,seed:2027,skill_ids:[firstSkill] };
function question(number, answer_type, seed = number) {
  const points = answer_type === "OPEN" ? 4 : 1;
  return {schema_version:"question-v3",id:`00000000-0000-5000-8000-${String(seed).padStart(12,"0")}`,number,difficulty:"P1",skill_ids:[`exam.${firstSkill}`],answer_type,
    statement:`Syntetyczny przykład formularza ${seed}.\n${answer_type === "CHOICE" ? "A. 1\nB. 2\nC. 3\nD. 4" : answer_type === "TRUE_FALSE" ? "1. Zdanie pierwsze.\n2. Zdanie drugie." : "Oblicz wynik i uzasadnij."}`,
    answer:answer_type === "CHOICE" ? "B" : answer_type === "TRUE_FALSE" ? "P;F" : "2",solution_steps:["Rozwiązanie przeznaczone dla nauczyciela."],points,
    scoring_rubric:Array.from({length:points},(_,i)=>({criterion:`Etap ${i+1}.`,points:1})),estimated_minutes:answer_type === "OPEN" ? 12 : 2,assumptions:[],
    verification_spec:{kind:"EXAM",skill:firstSkill,seed,difficulty:"P1",parameters:{a:1,b:2}},source_kind:"ORIGINAL",source_refs:[],template_version:"exam-v1",validator_status:"REQUIRES_REVIEW",validator_version:null,review_reason:"NOT_YET_VALIDATED"};
}
const worksheet={schema_version:"worksheet-v3",template_version:"exam-v1",provider:"exam",status:"REQUIRES_REVIEW",title:"Zadania autorskie",parameters,total_points:6,estimated_minutes:16,
  questions:[question(1,"CHOICE"),question(2,"TRUE_FALSE"),question(3,"OPEN")]};
test("exam schema admits all three public answer forms and preserves exact requested scope",()=>{
  assert.equal(isExamGenerationRequest(parameters),true); assert.equal(isWorksheet(worksheet,parameters),true);
  assert.equal(isWorksheet(worksheet,{...parameters,skill_ids:["other"]}),false);
  assert.equal(isWorksheet(worksheet,{...parameters,topic:"BASIC_MATHEMATICS"}),false);
  for(const patch of [{count:0},{count:31},{duration_minutes:181},{seed:1e9},{skill_ids:[]},{skill_ids:[firstSkill,firstSkill]},{skill_ids:["../secret"]},{skill_ids:["unknown_exam_family"]},{private:true}])
    assert.equal(isExamGenerationRequest({...parameters,...patch}),false);
});
test("exam question rejects invalid form, rubric, invented approval, internal fields and excess bounds",()=>{
  for(const mutate of [q=>q.answer_type="SHORT",q=>q.points=5,q=>q.estimated_minutes=13,q=>q.assumptions=["extra"],q=>q.statement="x".repeat(1801),
    q=>q.answer="x".repeat(301),q=>q.solution_steps=["x".repeat(1501)],q=>q.scoring_rubric[0].points=3,q=>q.scoring_rubric.pop(),
    q=>q.verification_spec.parameters.a=1.5,q=>q.verification_spec.parameters.a=1000000001,q=>q.verification_spec.parameters={},q=>q.verification_spec.kind="CURRICULUM",
    q=>q.verification_spec.parameters=Object.fromEntries(Array.from({length:21},(_,i)=>[`p${i}`,i])),q=>q.verification_spec.seed=-1,
    q=>q.skill_ids=["catalog."+firstSkill],q=>q.validator_status="VERIFIED",q=>q.validator_version="exam-check-v1",q=>q.review_reason=null,
    q=>q.source_refs=["answer-key"],q=>q.source_kind="GENERATED",q=>q.id="not-uuid",q=>q.correct_option="B"]){
    const copy=structuredClone(worksheet.questions[2]); mutate(copy); assert.equal(isExamQuestion(copy),false);
  }
  const changed=structuredClone(worksheet.questions[2]);changed.answer="999";
  assert.equal(isExamQuestion(changed),true,"structural acceptance never claims mathematical correctness");
});
test("exam totals accept thirty four-point twelve-minute questions while frozen worksheets retain old restrictions",()=>{
  const full={...worksheet,parameters:{...parameters,count:30},questions:Array.from({length:30},(_,i)=>question(i+1,"OPEN")),total_points:120,estimated_minutes:360};
  assert.equal(isWorksheet(full),true);
  for(const patch of [{total_points:121},{estimated_minutes:361},{questions:[...full.questions,question(31,"OPEN")]},{provider:"curriculum"},{template_version:"curriculum-v1"}]) assert.equal(isWorksheet({...full,...patch}),false);
  for(const fixture of ["mock-preview.json","curriculum-worksheet.json"]){const old=JSON.parse(readFileSync(`tests/fixtures/${fixture}`,"utf8"));assert.equal(isWorksheet(old),true);
    const forged=structuredClone(old);forged.questions[0].points=4;assert.equal(isWorksheet(forged),false);}
});
test("exam catalogue carries typed forms and rejects wrong version, hidden fields and orphan topics",()=>{
  const value={version:"exam-v1",scope:"EXAM_PRACTICE",areas:[{id:"I",title:"Liczby"}],skills:[{id:firstSkill,area_id:"I",title:"Wybór",max_count:30,format:"CHOICE"}],limitations:["Autorskie zadania, nie arkusz CKE."]};
  assert.equal(isExamCatalogue(value),true);assert.equal(isGeneratorCatalogue(value),false);
  for(const patch of [{version:"curriculum-v1"},{scope:"BASIC_TOPICS"},{private:"hidden"},{skills:[{...value.skills[0],format:"SHORT"}]},{skills:[{...value.skills[0],area_id:"II"}]},{skills:[value.skills[0],value.skills[0]]}]) assert.equal(isExamCatalogue({...value,...patch}),false);
});
test("editing preserves format and skill and recalculates totals without modifying the original",()=>{
  const batch={...worksheet,parameters:{...parameters,count:1},questions:[question(1,"OPEN",100)],total_points:4,estimated_minutes:12};
  assert.throws(()=>replaceQuestion(worksheet,worksheet.questions[0].id,batch),/wariantu/);
  const replaced=replaceQuestion(worksheet,worksheet.questions[2].id,batch);
  assert.equal(replaced.questions[2].id,batch.questions[0].id);assert.equal(replaced.questions[2].number,3);
  const removed=removeQuestion(replaced,replaced.questions[0].id);assert.equal(removed.questions.length,2);assert.equal(removed.total_points,5);assert.equal(removed.estimated_minutes,14);
  assert.equal(worksheet.questions[2].id,question(3,"OPEN").id);
});
async function reportFor(value){return {schema_version:"math-report-v1",validator_version:"exam-check-v1",worksheet_hash:await contentHash(value),status:"VERIFIED",approval_status:"UNAPPROVED",
  results:await Promise.all(value.questions.map(async q=>({question_id:q.id,number:q.number,content_hash:await contentHash(q),status:"VERIFIED",computed_answer:q.answer,
    checks:["STATEMENT","DOMAIN","ANSWER","SUBSTITUTION","STEPS","RUBRIC"].map(code=>({code,status:"PASSED",detail:"Syntetyczny raport kontraktu."}))})))};}
test("new material keeps VERIFIED and teacher approval separate and hashes exact question content",async()=>{
  const report=await reportFor(worksheet),id=randomUUID(),input={request_id:id,title:"Zadania autorskie",worksheet};assert.equal(isMaterialCreate(input),true);
  assert.equal(await isMathReport(report,worksheet),true);assert.equal(await isMathReport({...report,validator_version:"curriculum-check-v1"},worksheet),false);
  const material={id,title:input.title,status:"DRAFT",created_at:"2026-09-20T12:00:00Z",validation_status:"VERIFIED",question_count:3,content:{schema_version:"material-v1",worksheet,report,approval:null}};
  assert.deepEqual(await readMaterial(material,input),material);await assert.rejects(()=>readMaterial({...material,status:"READY"}));
  const approved=structuredClone(material);approved.status="READY";approved.content.approval={schema_version:"approval-v1",status:"APPROVED",reviewer:"LOCAL_TUTOR",approved_at:material.created_at,content_hash:await approvalHash(material)};
  assert.deepEqual(await readMaterial(approved),approved);
  const changed=structuredClone(approved);changed.content.worksheet.questions[0].statement+="Zmiana.";await assert.rejects(()=>readMaterial(changed));
});
test("exam assessments and mixed history count final answers and never invent earned points",()=>{
  const empty=JSON.parse(readFileSync("tests/fixtures/progress-empty.json","utf8"));
  const items=worksheet.questions.map((q,i)=>({question_id:q.id,number:q.number,answer:i===2?"":"B",assistance:"INDEPENDENT",seconds:i===2?null:30,error_kind:"UNKNOWN",statement:q.statement,expected_answer:q.answer,skill_id:q.skill_ids[0],grade:i===0?"CORRECT":i===1?"INCORRECT":"UNANSWERED"}));
  const assessment={id:randomUUID(),material_id:randomUUID(),student_id:empty.student.id,created_at:empty.generated_at,material_title:worksheet.title,student_pseudonym:empty.student.pseudonym,
    report:{evaluator_version:"exam-answers-v1",items,skills:[{skill_id:`exam.${firstSkill}`,total:3,correct:1,incorrect:1,unanswered:1,unrecognized:0,independent_correct:1}]}};
  assert.equal(isAssessment(assessment),true);assert.equal(isAssessment({...assessment,report:{...assessment.report,evaluator_version:"curriculum-answers-v1"}}),false);
  const forged=structuredClone(assessment);forged.report.items[0].awarded_points=1;assert.equal(isAssessment(forged),false);
  const summary=summarizeProgress([assessment]);assert.deepEqual(summary[2],{skill_id:`exam.${firstSkill}`,total:3,correct:1,incorrect:1,unanswered:1,unrecognized:0,independent_correct:1,independent:3,hinted:0,guided:0,assistance_unknown:0,timed:2,seconds_total:60});
  assert.equal(isProgress({...empty,assessments:[assessment],skills:summary}),true);
  const altered=structuredClone(summary);altered[2].correct=4;assert.equal(isProgress({...empty,assessments:[assessment],skills:altered}),false);
});

test("history combines legacy, thematic and exam answers in canonical order without point weighting",()=>{
  const old=JSON.parse(readFileSync("tests/fixtures/progress-data.json","utf8"));
  const thematicQuestion=JSON.parse(readFileSync("tests/fixtures/curriculum-worksheet.json","utf8")).questions[0];
  function assessment(q,evaluator_version){const item={question_id:q.id,number:1,answer:q.answer,assistance:"HINT",seconds:40,error_kind:"UNKNOWN",statement:q.statement,expected_answer:q.answer,skill_id:q.skill_ids[0],grade:"CORRECT"};
    return {id:randomUUID(),material_id:randomUUID(),student_id:old.student.id,created_at:old.assessments[0].created_at,material_title:"Syntetyczny materiał",student_pseudonym:old.student.pseudonym,
      report:{evaluator_version,items:[item],skills:[{skill_id:item.skill_id,total:1,correct:1,incorrect:0,unanswered:0,unrecognized:0,independent_correct:0}]}};}
  const catalog=assessment(thematicQuestion,"curriculum-answers-v1"),exam=assessment(worksheet.questions[2],"exam-answers-v1");
  const records=[...old.assessments,exam,catalog],summary=summarizeProgress(records);
  assert.deepEqual(summary.slice(0,2),old.skills);
  assert.deepEqual(summary.slice(2).map(row=>row.skill_id),[thematicQuestion.skill_ids[0],worksheet.questions[2].skill_ids[0]].sort());
  for(const row of summary.slice(2)) assert.deepEqual(row,{skill_id:row.skill_id,total:1,correct:1,incorrect:0,unanswered:0,unrecognized:0,independent_correct:0,independent:0,hinted:1,guided:0,assistance_unknown:0,timed:1,seconds_total:40});
  assert.equal(isProgress({...old,assessments:records,skills:summary}),true);
  assert.equal(summary.find(row=>row.skill_id===exam.report.items[0].skill_id).correct,1,"four-point task still contributes one final-answer result");
});

test("exam identifiers use the generated catalogue allowlist rather than syntax alone",()=>{
  const catalogue=JSON.parse(readFileSync("tests/fixtures/exam-catalogue.json","utf8"));
  assert.equal(catalogue.skills.length,28);assert.equal(isExamCatalogue(catalogue),true);
  for(const row of catalogue.skills) assert.equal(examSkillId(row.id),true);
  for(const id of ["unknown_exam_family","constructor","toString","__proto__","percent","exam."+firstSkill]) assert.equal(examSkillId(id),false);
  const forged=structuredClone(worksheet.questions[0]);forged.verification_spec.skill="unknown_exam_family";forged.skill_ids=["exam.unknown_exam_family"];
  assert.equal(isExamQuestion(forged),false);
  assert.equal(isExamCatalogue({...catalogue,skills:[{...catalogue.skills[0],id:"unknown_exam_family"}]}),false);
});
