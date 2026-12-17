import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { loadStage5 } from "./load-stage5.mjs";

const { isWorksheet, isCurriculumGenerationRequest } = await loadStage5("src/lib/generator-validate.ts");
const { isCurriculumQuestion } = await loadStage5("src/lib/curriculum-validate.ts");
const { isGeneratorCatalogue } = await loadStage5("src/lib/generator-catalogue.ts");
const { readEdition } = await loadStage5("src/lib/edition-validate.ts");
const { contentHash } = await loadStage5("src/lib/validation-hash.ts");
const { isMathReport } = await loadStage5("src/lib/validation-validate.ts");
const { replaceQuestion, removeQuestion } = await loadStage5("src/lib/editor-operations.ts");
const { renderEdition } = await loadStage5("src/lib/editions/render.ts");
const { renderDocx } = await loadStage5("src/lib/editions/docx.ts");
const parameters = { topic: "BASIC_MATHEMATICS", kind: "WORKSHEET", difficulty: "P1", count: 2, duration_minutes: 45, seed: 2027, skill_ids: ["fractions", "percent"] };
function question(number, skill, seed = number) {
  return { schema_version: "question-v2", id: `00000000-0000-5000-8000-${String(seed).padStart(12, "0")}`, number, difficulty: "P1", skill_ids: [`catalog.${skill}`], answer_type: "SHORT",
    statement: `Zadanie ${skill}: wariant ${seed}.`, answer: "3/2", solution_steps: ["Sprowadzamy do wspólnego mianownika.", "Wynik wynosi 3/2."],
    points: 2, scoring_rubric: [{ criterion: "Obliczenie wyniku.", points: 2 }], estimated_minutes: 4, assumptions: ["Liczby rzeczywiste."],
    verification_spec: { kind: "CURRICULUM", skill, seed, difficulty: "P1", parameters: { a: 2, b: 3 } },
    source_kind: "ORIGINAL", source_refs: [], template_version: "curriculum-v1", validator_status: "REQUIRES_REVIEW", validator_version: null, review_reason: "NOT_YET_VALIDATED" };
}
const worksheet = { schema_version: "worksheet-v2", template_version: "curriculum-v1", provider: "curriculum", status: "REQUIRES_REVIEW", title: "Matematyka — zestaw",
  parameters, total_points: 4, estimated_minutes: 8, questions: [question(1, "fractions"), question(2, "percent")] };
test("curriculum request keeps a bounded unique topic list and preserves the complete request", () => {
  assert.equal(isCurriculumGenerationRequest(parameters), true);
  assert.equal(isWorksheet(worksheet, parameters), true);
  assert.equal(isWorksheet(worksheet, { ...parameters, skill_ids: ["percent", "fractions"] }), false);
  for (const patch of [{ count: 31 }, { count: 0 }, { count: 2.1 }, { duration_minutes: 181 }, { seed: 1e9 },
    { skill_ids: [] }, { skill_ids: ["fractions", "fractions"] }, { skill_ids: ["../secrets"] }, { extra: true }]) {
    assert.equal(isCurriculumGenerationRequest({ ...parameters, ...patch }), false);
  }
});
test("new worksheet and question reject structural inconsistencies and claimed verification", () => {
  for (const mutate of [
    (v) => v.questions[0].verification_spec.skill = "percent",
    (v) => v.questions[0].verification_spec.parameters.a = 2.5,
    (v) => v.questions[0].verification_spec.parameters.secret = "text",
    (v) => v.questions[0].verification_spec.seed = -1,
    (v) => v.questions[0].verification_spec.difficulty = "P0",
    (v) => v.questions[0].validator_status = "VERIFIED",
    (v) => v.questions[0].points = 1,
    (v) => v.questions[0].source_refs = ["ai-call:fake"],
    (v) => v.questions[0].assumptions = [],
    (v) => v.questions[0].solution_steps = ["x".repeat(1501)],
    (v) => v.questions[0].answer = "x".repeat(301),
    (v) => v.questions[1].id = v.questions[0].id,
    (v) => v.total_points = 5,
    (v) => v.estimated_minutes = 10,
    (v) => v.parameters.skill_ids = ["fractions"],
    (v) => v.owner_id = "private",
  ]) { const copy = structuredClone(worksheet); mutate(copy); assert.equal(isWorksheet(copy), false); }
  const changedAnswer = structuredClone(worksheet.questions[0]); changedAnswer.answer = "999";
  assert.equal(isCurriculumQuestion(changedAnswer), true, "structural validation does not claim mathematical correctness");
});
test("maximum worksheet has thirty tasks while old v1 remains unchanged", () => {
  const maximum = { ...worksheet, parameters: { ...parameters, count: 30 }, questions: Array.from({length:30}, (_,i) => question(i+1, "fractions")),
    total_points: 60, estimated_minutes: 120 };
  assert.equal(isWorksheet(maximum), true);
  const old = JSON.parse(readFileSync("tests/fixtures/mock-preview.json", "utf8"));
  assert.equal(isWorksheet(old), true);
  assert.equal(isWorksheet({ ...old, parameters: { ...old.parameters, count: 11 } }), false);
});
test("catalogue refuses duplicate or ungrouped topics and hidden fields", () => {
  const catalogue = { version:"curriculum-v1", areas:[{id:"I",title:"Liczby rzeczywiste"}], skills:[{id:"fractions",area_id:"I",title:"Ułamki",max_count:30}], scope:"BASIC_TOPICS", limitations:["Zakres typów zadań jest opisany."] };
  assert.equal(isGeneratorCatalogue(catalogue), true);
  assert.equal(isGeneratorCatalogue({ ...catalogue, skills:[...catalogue.skills,...catalogue.skills] }), false);
  assert.equal(isGeneratorCatalogue({ ...catalogue, skills:[{...catalogue.skills[0],area_id:"XX"}] }), false);
  assert.equal(isGeneratorCatalogue({ ...catalogue, private:"secret" }), false);
});
test("replacement preserves topic, refuses duplicates, and removal recalculates totals", () => {
  const wrong = { ...worksheet, parameters: { ...parameters, count:1, skill_ids:["percent"] }, questions:[question(1,"percent",123)], total_points:2, estimated_minutes:4 };
  assert.throws(() => replaceQuestion(worksheet, worksheet.questions[0].id, wrong), /tego tematu/);
  const candidate = { ...wrong, parameters:{...wrong.parameters,skill_ids:["fractions"]}, questions:[question(1,"fractions",123)] };
  const copy = replaceQuestion(worksheet, worksheet.questions[0].id, candidate);
  assert.equal(copy.questions[0].skill_ids[0],"catalog.fractions");
  assert.notEqual(copy.questions[0].id, worksheet.questions[0].id);
  assert.equal(removeQuestion(copy, copy.questions[1].id).total_points, 2);
  assert.equal(worksheet.questions.length,2);
});
const id = "00000000-0000-4000-8000-000000000001";
const student = { schema_version:"edition-v1", id, title:"Matematyka — karta pracy", instructions:"Rozwiąż zadania. Zapisz obliczenia i uzasadnienia.",
  duration_minutes:45, estimated_minutes:8,total_points:4,audience:"STUDENT",questions:worksheet.questions.map(({number,statement,points})=>({number,statement,points})) };
const {embeddedMathFont}=await loadStage5("src/lib/editions/math-font.ts");
test("new editions keep student projections free of answers across HTML and DOCX", () => {
  assert.deepEqual(readEdition(student,id,"student"),student);
  const teacher = { ...student, audience:"TEACHER", questions:worksheet.questions.map(({number,statement,points,answer,solution_steps,scoring_rubric})=>({number,statement,points,answer,solution_steps,scoring_rubric})) };
  assert.throws(()=>readEdition({...student,questions:teacher.questions},id,"student"));
  assert.throws(()=>renderDocx(teacher,id,"student"));
  const html = renderEdition(student), docx = Buffer.from(renderDocx(student,id,"student")).toString("utf8");
  assert.match(html,/Matematyka — karta pracy/); assert.match(docx,/Matematyka — karta pracy/);
  // Exclude only the exact static font bytes: base64 can coincidentally contain "3/2".
  assert.ok(html.includes(embeddedMathFont));
  assert.doesNotMatch(html.replace(embeddedMathFont," ")+docx,/3\/2|Sprowadzamy/);
  assert.match(renderEdition(teacher).replace(embeddedMathFont," "),/3\/2/);
});
test("report version must match worksheet and its exact content hashes", async () => {
  const report = {schema_version:"math-report-v1",validator_version:"curriculum-check-v1",worksheet_hash:await contentHash(worksheet),status:"VERIFIED",approval_status:"UNAPPROVED",
    results:await Promise.all(worksheet.questions.map(async (q)=>({question_id:q.id,number:q.number,content_hash:await contentHash(q),status:"VERIFIED",computed_answer:q.answer,
      checks:["STATEMENT","DOMAIN","ANSWER","SUBSTITUTION","STEPS","RUBRIC"].map(code=>({code,status:"PASSED",detail:"Sprawdzono."}))})))};
  assert.equal(await isMathReport(report,worksheet),true);
  assert.equal(await isMathReport({...report,validator_version:"linear-check-v1"},worksheet),false);
  assert.equal(await isMathReport({...report,approval_status:"APPROVED"},worksheet),false);
  const modified=structuredClone(worksheet);modified.questions[0].answer="999";
  assert.equal(await isMathReport(report,modified),false);
});

const { isAssessment } = await loadStage5("src/lib/assessment-validate.ts");
const { isAssessmentCreate } = await loadStage5("src/lib/assessment-input.ts");
test("curriculum assessment accepts thirty keyed answers with known skills and consistent aggregates", () => {
  const answers = Array.from({length:30}, (_,index) => ({question_id:question(index+1,"percent").id,answer:"20",assistance:"INDEPENDENT",seconds:10,error_kind:"UNKNOWN"}));
  const input = {request_id:id,student_id:id,material_id:id,expected_hash:"a".repeat(64),confirmed:true,answers};
  assert.equal(isAssessmentCreate(input),true);
  assert.equal(isAssessmentCreate({...input,answers:[...answers,answers[0]]}),false);
  const result = {id,student_id:id,material_id:id,created_at:"2026-09-19T10:00:00Z",material_title:"Zestaw",student_pseudonym:"TEST",
    report:{evaluator_version:"curriculum-answers-v1",items:answers.map((answer,index)=>({...answer,number:index+1,statement:"Oblicz procent.",expected_answer:"20",skill_id:"catalog.percent",grade:"CORRECT"})),
      skills:[{skill_id:"catalog.percent",total:30,correct:30,incorrect:0,unanswered:0,unrecognized:0,independent_correct:30}]}};
  assert.equal(isAssessment(result),true);
  assert.equal(isAssessment({...result,report:{...result.report,evaluator_version:"linear-answers-v1"}}),false);
  const forged=structuredClone(result);forged.report.skills[0].correct=29;
  assert.equal(isAssessment(forged),false);
});

const { isProgress } = await loadStage5("src/lib/progress-validate.ts");
const { summarizeProgress } = await loadStage5("src/lib/progress-summary.ts");
const progressFixture = JSON.parse(readFileSync("tests/fixtures/progress-data.json","utf8"));
function curriculumAssessment(samples, rowId = "10000000-0000-4000-8000-000000000001") {
  const items = samples.map((sample,index)=>({question_id:question(index+1,sample.skill_id.slice(8)).id,number:index+1,answer:"20",statement:"Zadanie z katalogu.",
    expected_answer:"20",error_kind:"UNKNOWN",...sample}));
  const skillIds=[...new Set(items.map(item=>item.skill_id))].sort();
  const skills=skillIds.map(skill_id=>{
    const rows=items.filter(item=>item.skill_id===skill_id);
    return {skill_id,total:rows.length,correct:rows.filter(item=>item.grade==="CORRECT").length,incorrect:rows.filter(item=>item.grade==="INCORRECT").length,
      unanswered:rows.filter(item=>item.grade==="UNANSWERED").length,unrecognized:rows.filter(item=>item.grade==="UNRECOGNIZED").length,
      independent_correct:rows.filter(item=>item.grade==="CORRECT" && item.assistance==="INDEPENDENT").length};
  });
  return {id:rowId,student_id:progressFixture.student.id,material_id:"20000000-0000-4000-8000-000000000001",
    created_at:progressFixture.assessments[0].created_at,student_pseudonym:"TEST",material_title:"Zestaw katalogowy",
    report:{evaluator_version:"curriculum-answers-v1",items,skills}};
}
test("mixed progress keeps legacy rows and independently totals alphabetically ordered catalogue skills", ()=>{
  const assessment=curriculumAssessment([
    {skill_id:"catalog.root",grade:"UNANSWERED",assistance:"UNKNOWN",seconds:null,answer:""},
    {skill_id:"catalog.percent",grade:"CORRECT",assistance:"INDEPENDENT",seconds:0},
    {skill_id:"catalog.percent",grade:"INCORRECT",assistance:"GUIDED",seconds:60,answer:"10"},
  ]);
  const expected=[...progressFixture.skills,
    {skill_id:"catalog.percent",total:2,correct:1,incorrect:1,unanswered:0,unrecognized:0,independent_correct:1,independent:1,hinted:0,guided:1,assistance_unknown:0,timed:2,seconds_total:60},
    {skill_id:"catalog.root",total:1,correct:0,incorrect:0,unanswered:1,unrecognized:0,independent_correct:0,independent:0,hinted:0,guided:0,assistance_unknown:1,timed:0,seconds_total:null}];
  const records=[...progressFixture.assessments,assessment];
  assert.deepEqual(summarizeProgress(records),expected);
  const progress={...progressFixture,assessments:records,skills:expected};
  assert.equal(isProgress(progress),true);
  for(const change of [
    value=>value.skills.pop(),
    value=>value.skills.push({...expected[3],skill_id:"catalog.mean"}),
    value=>value.skills.reverse(),
    value=>value.skills[2].seconds_total=0,
    value=>value.skills[2].total=3,
    value=>value.skills[2].independent_correct=2,
    value=>value.skills[3].seconds_total=0,
  ]) {const forged=structuredClone(progress);change(forged);assert.equal(isProgress(forged),false);}
});
test("history admits fifty thirty-task attempts and exact maximum measured seconds without deduplicating repeated tasks", ()=>{
  const samples=Array.from({length:30},()=>({skill_id:"catalog.percent",grade:"CORRECT",assistance:"INDEPENDENT",seconds:86400}));
  const records=Array.from({length:50},(_,index)=>curriculumAssessment(samples,`10000000-0000-4000-8000-${String(index+1).padStart(12,"0")}`));
  const skills=summarizeProgress(records);
  const total=skills.find(skill=>skill.skill_id==="catalog.percent");
  assert.equal(total.total,1500); assert.equal(total.correct,1500); assert.equal(total.independent_correct,1500);
  assert.equal(total.timed,1500); assert.equal(total.seconds_total,129600000);
  const progress={...progressFixture,assessments:records,skills,has_older_records:true};
  assert.equal(isProgress(progress),true);
  assert.equal(isProgress({...progress,assessments:[...records,records[0]]}),false);
  const falseCount=structuredClone(progress); falseCount.skills[2].total=1499;
  assert.equal(isProgress(falseCount),false);
});
