import {bankHash,bankId} from "./cke-bank";
export type WorkState="ASSIGNED"|"IN_PROGRESS"|"SUBMITTED"|"GRADED";
export type WorkRule={task_id:string;max_points:number;mode:"MANUAL"|"CHOICE"|"NUMBER"|"TRUE_FALSE";expected:string;key_reviewed:boolean;statement:string;hints:string[];solution:string;topics:string[]};
export type WorkSummary={student_label?:string;id:string;title:string;state:WorkState;version:number;created_at:string;due_date:string|null;task_count:number;answered_count:number;max_points:number;points:number|null;submitted_at:string|null;graded_at:string|null};
export type WorkTask={id:string;number:string;document_id:string;source_title:string;page_start:number;page_end:number;allowed_pages:number[];max_points:number;topics:string[];statement:string;mode:WorkRule["mode"];answer:string;saved_at:string|null;hints:string[];hint_count:number;checks:number;check_result:"NOT_CHECKED"|"MATCH"|"NO_MATCH"|"UNRECOGNIZED";points:number|null;feedback:string;solution:string};
export type WorkView=WorkSummary&{schema_version:"cke-assignment-view-v1";audience:"student"|"teacher";instructions:string;tasks:WorkTask[];feedback:string;ai_enabled:boolean;ai_status:"NONE"|"PENDING"|"COMPLETE"|"FAILED"|"UNKNOWN"|"OVERRUN";ai_pending:boolean;math_status:"NOT_EVALUATED";student_id?:string;set_id?:string;rules?:WorkRule[];ai_calls?:{id:string;state:string;counted_grosz:number;created_at:string}[]};
export type WorkList={audience:"student"|"teacher";schema_version:"cke-assignment-list-v1";items:WorkSummary[];total:number;offset:number;limit:20};
export type WorkStudents={schema_version:"cke-student-options-v1";items:{id:string;pseudonym:string}[];total:number;offset:number;limit:20};
export type WorkTopic={topic:string;points:number;max_points:number;tasks:number;assisted:number;assignment_id:string;task_id:string};
export type WorkProgress={schema_version:"cke-progress-v1";totals:Record<WorkState,number>;topics:WorkTopic[];plan:(WorkTopic&{due_date:string;instruction:string})[];window:200;sample_size:number};
export const workState:Record<WorkState,string>={ASSIGNED:"Do zrobienia",IN_PROGRESS:"W trakcie",SUBMITTED:"Czeka na ocenę",GRADED:"Oceniony"};
export const checkLabel:Record<WorkTask["check_result"],string>={NOT_CHECKED:"Jeszcze nie sprawdzono",MATCH:"Wynik zgodny ze sprawdzonym kluczem",NO_MATCH:"Wynik różni się od klucza — sprawdź obliczenia",UNRECOGNIZED:"Nie rozpoznano zapisu. To nie jest ocena błędnej matematyki"};
const obj=(v:unknown):v is Record<string,unknown>=>!!v&&typeof v==="object"&&!Array.isArray(v);
const txt=(v:unknown,max=4000):v is string=>typeof v==="string"&&v.length<=max&&!/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/.test(v);
const int=(v:unknown,min=0,max=1000000):v is number=>typeof v==="number"&&Number.isInteger(v)&&v>=min&&v<=max;
const date=(v:unknown):boolean=>typeof v==="string"&&v.length<=50&&Number.isFinite(Date.parse(v));
const nullableDate=(v:unknown)=>v===null||date(v);
const arrayText=(v:unknown,max:number,size=4000):v is string[]=>Array.isArray(v)&&v.length<=max&&v.every(t=>txt(t,size));
const only=(v:Record<string,unknown>,keys:string[])=>Object.keys(v).every(k=>keys.includes(k));
const modes=["MANUAL","CHOICE","NUMBER","TRUE_FALSE"];
const summaryKeys=["id","title","state","version","created_at","due_date","task_count","answered_count","max_points","points","submitted_at","graded_at"];
export function isWorkSummary(v:unknown):v is WorkSummary & Record<string,unknown> {return obj(v)&&bankId(v.id)&&txt(v.title,200)&&Object.hasOwn(workState,String(v.state))&&int(v.version,1)&&date(v.created_at)&&nullableDate(v.due_date)&&int(v.task_count,1,50)&&int(v.answered_count,0,v.task_count)&&int(v.max_points,1,1000)&&(v.state==="GRADED"?int(v.points,0,v.max_points):v.points===null)&&nullableDate(v.submitted_at)&&nullableDate(v.graded_at);}
export function isWorkRule(v:unknown):v is WorkRule{return obj(v)&&only(v,["task_id","max_points","mode","expected","key_reviewed","statement","hints","solution","topics"])&&bankHash(v.task_id)&&int(v.max_points,1,20)&&modes.includes(v.mode as string)&&txt(v.expected,120)&&typeof v.key_reviewed==="boolean"&&txt(v.statement)&&arrayText(v.hints,3,1000)&&txt(v.solution)&&arrayText(v.topics,13,100);}
export function isWorkTask(v:unknown):v is WorkTask{return obj(v)&&only(v,["id","number","document_id","source_title","page_start","page_end","allowed_pages","max_points","topics","statement","mode","answer","saved_at","hints","hint_count","checks","check_result","points","feedback","solution"])&&bankHash(v.id)&&txt(v.number,8)&&bankHash(v.document_id)&&txt(v.source_title,300)&&int(v.page_start,1,150)&&int(v.page_end,v.page_start,150)&&Array.isArray(v.allowed_pages)&&v.allowed_pages.length===v.page_end-Math.max(1,v.page_start-1)+1&&v.allowed_pages.every((n,i)=>n===Math.max(1,Number(v.page_start)-1)+i)&&int(v.max_points,1,20)&&arrayText(v.topics,13,100)&&txt(v.statement)&&modes.includes(v.mode as string)&&txt(v.answer,3000)&&nullableDate(v.saved_at)&&arrayText(v.hints,3,1000)&&int(v.hint_count,v.hints.length,3)&&int(v.checks,0,3)&&Object.hasOwn(checkLabel,String(v.check_result))&&(v.points===null||int(v.points,0,v.max_points))&&txt(v.feedback,2000)&&txt(v.solution);}
export function isWorkView(v:unknown):v is WorkView {
 if(!obj(v)||!isWorkSummary(v)||v.schema_version!=="cke-assignment-view-v1"||!["student","teacher"].includes(v.audience as string)||!only(v,[...summaryKeys,"schema_version","audience","instructions","tasks","feedback","ai_enabled","ai_status","ai_pending","math_status",...(v.audience==="teacher"?["student_id","set_id","rules","ai_calls"]:[])]))return false;
 if(!txt(v.instructions,1500)||!Array.isArray(v.tasks)||v.tasks.length!==v.task_count||!v.tasks.every(isWorkTask)||new Set(v.tasks.map(t=>t.id)).size!==v.task_count||!txt(v.feedback,3000)||typeof v.ai_enabled!=="boolean"||typeof v.ai_pending!=="boolean"||!["NONE","PENDING","COMPLETE","FAILED","UNKNOWN","OVERRUN"].includes(v.ai_status as string)||v.math_status!=="NOT_EVALUATED")return false;
 if(v.tasks.reduce((n,t)=>n+t.max_points,0)!==v.max_points)return false;
 if(v.state!=="GRADED"&&(v.feedback!==""||v.tasks.some(t=>t.solution!==""||t.feedback!==""||t.points!==null)))return false;
 if(v.state==="GRADED"&&v.tasks.reduce((n,t)=>n+(t.points??-10000),0)!==v.points)return false;
 return v.audience==="student"||bankId(v.student_id)&&bankId(v.set_id)&&Array.isArray(v.rules)&&v.rules.length===v.tasks.length&&v.rules.every((r,i)=>isWorkRule(r)&&r.task_id===(v.tasks as WorkTask[])[i].id)&&(v.ai_calls===undefined||Array.isArray(v.ai_calls)&&v.ai_calls.length<=2&&v.ai_calls.every(c=>obj(c)&&bankId(c.id)&&["PENDING","COMPLETE","FAILED","UNKNOWN","OVERRUN"].includes(c.state as string)&&int(c.counted_grosz)&&date(c.created_at)));
}
function page(v:Record<string,unknown>):boolean{return int(v.total)&&int(v.offset)&&v.limit===20&&Array.isArray(v.items)&&v.items.length===Math.min(20,Math.max(0,v.total-v.offset));}
export function isWorkList(v:unknown):v is WorkList{return obj(v)&&v.schema_version==="cke-assignment-list-v1"&&["student","teacher"].includes(v.audience as string)&&page(v)&&Array.isArray(v.items)&&v.items.every(i=>obj(i)&&only(i,[...summaryKeys,...(v.audience==="teacher"?["student_label"]:[])])&&isWorkSummary(i)&&(v.audience!=="teacher"||txt(i.student_label,100)));}
export function isWorkStudents(v:unknown):v is WorkStudents{return obj(v)&&v.schema_version==="cke-student-options-v1"&&page(v)&&Array.isArray(v.items)&&v.items.every(i=>obj(i)&&bankId(i.id)&&txt(i.pseudonym,100));}
const topic=(v:unknown):v is WorkTopic & Record<string,unknown>=>obj(v)&&txt(v.topic,100)&&int(v.max_points,1,200000)&&int(v.points,0,v.max_points)&&int(v.tasks,1,10000)&&int(v.assisted,0,v.tasks)&&bankId(v.assignment_id)&&bankHash(v.task_id);
export function isWorkProgress(v:unknown):v is WorkProgress{return obj(v)&&v.schema_version==="cke-progress-v1"&&v.window===200&&int(v.sample_size,0,200)&&obj(v.totals)&&Object.keys(v.totals).length===4&&Object.keys(workState).every(s=>int((v.totals as Record<string,unknown>)[s],0,200))&&Array.isArray(v.topics)&&v.topics.length<=14&&v.topics.every(topic)&&Array.isArray(v.plan)&&v.plan.length<=3&&v.plan.every(t=>obj(t)&&topic(t)&&date(t.due_date)&&txt(t.instruction,1000));}
export function workResponse(path:string,method:string,v:unknown):boolean {
 if(path==="teacher/students")return isWorkStudents(v);
 if(path.endsWith("progress"))return isWorkProgress(v);
 if(path.endsWith("assignments")&&method==="GET")return isWorkList(v)&&v.audience===(path.startsWith("teacher/")?"teacher":"student");
 if(!isWorkView(v)||v.audience!==(path.startsWith("teacher/")?"teacher":"student"))return false;
 return path.endsWith("assignments")||v.id===path.split("/")[2];
}
