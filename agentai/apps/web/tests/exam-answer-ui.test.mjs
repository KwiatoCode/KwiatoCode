import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import ts from "typescript";
import { loadStage5 } from "./load-stage5.mjs";
const require=createRequire(import.meta.url);
const labels=await loadStage5("src/lib/assessment-labels.ts");
const {isAssessmentCreate}=await loadStage5("src/lib/assessment-input.ts");
const source=readFileSync("src/components/assessments/answer-row.tsx","utf8");
const {outputText}=ts.transpileModule(source,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.CommonJS,jsx:ts.JsxEmit.ReactJSX,esModuleInterop:true}});
const loaded={exports:{}};
new Function("require","module","exports",outputText)((id)=>id==="@/lib/assessment-labels"?labels:id.endsWith(".module.css")?{statement:"statement",note:"note"}:require(id),loaded,loaded.exports);
const {AnswerRow}=loaded.exports;
const worksheet=JSON.parse(readFileSync("tests/fixtures/exam-worksheet.json","utf8"));
function find(element,type){if(!React.isValidElement(element))return null;if(element.type===type)return element;for(const child of React.Children.toArray(element.props.children)){const found=find(child,type);if(found)return found;}return null;}
const answer=q=>({question_id:q.id,answer:q.answer,assistance:"UNKNOWN",seconds:null,error_kind:"UNKNOWN"});
test("open answer input preserves paired exact numbers and announces the external entry hint",()=>{
  const pairs=worksheet.questions.filter(q=>q.answer_type==="OPEN"&&q.answer.includes(";"));assert(pairs.length>0);
  for(const q of pairs){let changed;const props={number:q.number,statement:q.statement,answerType:q.answer_type,value:answer(q),disabled:false,change:value=>{changed=value;}};
    const element=AnswerRow(props),field=find(element,"input"),html=renderToStaticMarkup(React.createElement(AnswerRow,props));
    assert.equal(field.props.type,undefined,"free text must retain fractions and delimiters");assert.equal(field.props.value,q.answer);
    field.props.onChange({target:{value:"3/4;-2"}});assert.equal(changed.answer,"3/4;-2");assert.equal(changed.question_id,q.id);
    assert.match(html,/Kilka liczb oddziel średnikiem/);assert.match(html,/Punkty za rozumowanie ocenia nauczyciel/);
    assert.match(html,new RegExp(`aria-describedby="answer-help-${q.number}"`));assert.match(html,new RegExp(`id="answer-help-${q.number}"`));
    assert.doesNotMatch(q.statement,/W polu odpowiedzi|sam wynik bez jednostek/);
  }
  const id="00000000-0000-4000-8000-000000000001";
  assert.equal(isAssessmentCreate({request_id:id,material_id:id,student_id:id,expected_hash:"a".repeat(64),confirmed:true,answers:worksheet.questions.map(answer)}),true);
});
test("ABCD offers only a blank or A-D while true-false retains the two decisions",()=>{
  const choice=worksheet.questions.find(q=>q.answer_type==="CHOICE"),tf=worksheet.questions.find(q=>q.answer_type==="TRUE_FALSE");
  for(const q of [choice,tf]){assert(q);const props={number:q.number,statement:q.statement,answerType:q.answer_type,value:answer(q),disabled:true,change:()=>{}};
    const element=AnswerRow(props),html=renderToStaticMarkup(React.createElement(AnswerRow,props));assert.match(html,/<fieldset[^>]*disabled/);assert.match(html,/class="statement"/);
    if(q===choice){const options=React.Children.toArray(find(element,"select").props.children);assert.deepEqual(options.map(option=>option.props.value),["","A","B","C","D"]);}
    else {assert.equal(find(element,"input").props.value,q.answer);assert.match(html,/Np. P;F/);}
  }
});
