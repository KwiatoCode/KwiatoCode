"use client";
import { useEffect,useState } from "react";
import { type Catalogue,type Grant,type Progress,type LearningSession,gradeLabel } from "@/lib/learning";
type Student={id:string;pseudonym:string};
type StudentData={grant:Grant;progress:Progress;sessions:LearningSession[];calls:{id:string;state:string;counted_grosz:number;created_at:string}[]};
async function read(path:string,body?:unknown){const r=await fetch(`/api/${path}`,{method:body?"PUT":"GET",headers:body?{"Content-Type":"application/json"}:{},body:body?JSON.stringify(body):undefined,cache:"no-store"});const value=await r.json();if(!r.ok)throw new Error(value.detail??"Nie potwierdzono operacji.");return value;}
export function TeachingPanel(){
  const [catalog,setCatalog]=useState<Catalogue|null>(null),[students,setStudents]=useState<Student[]>([]),[student,setStudent]=useState("");
  const [data,setData]=useState<StudentData|null>(null),[skills,setSkills]=useState<string[]>([]),[sessionBudget,setSessionBudget]=useState("0"),[monthBudget,setMonthBudget]=useState("0");
  const [review,setReview]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState(""),[message,setMessage]=useState("");
  useEffect(()=>{let alive=true;void Promise.all([read("tutoring/catalog"),read("students?limit=50")]).then(([c,s])=>{if(alive){setCatalog(c);setStudents(s.items);}}).catch(e=>{if(alive)setError(e.message);});return()=>{alive=false;};},[]);
  async function selectStudent(id:string){setStudent(id);setData(null);setReview(false);setMessage("");setError("");if(!id)return;setBusy(true);try{const next=await read(`tutoring/students/${id}`) as StudentData;setData(next);setSkills(next.grant.skills);setSessionBudget(String(next.grant.session_limit_grosz/100));setMonthBudget(String(next.grant.month_limit_grosz/100));}catch(e){setError((e as Error).message);}finally{setBusy(false);}}
  async function save(){if(!catalog||!data)return;setBusy(true);setError("");setMessage("");try{
    const grant=await read(`tutoring/students/${student}`,{version:data.grant.version,catalog_hash:catalog.catalog_hash,skills,confirm_review:review,session_limit_grosz:Math.round(Number(sessionBudget.replace(",","."))*100),month_limit_grosz:Math.round(Number(monthBudget.replace(",","."))*100)}) as Grant;
    setData({...data,grant});setReview(false);setMessage("Zapisano program ucznia. Cofnięte tematy nie są dostępne do dalszych odpowiedzi.");
  }catch(e){setError((e as Error).message);}finally{setBusy(false);}}
  return <section className="panel learning-panel"><h1>Program i postępy nauki</h1><p>Sprawdź przykłady, rozwiązania i wskazówki. Zatwierdzenie programu jest osobne od walidacji matematycznej.</p>
    <p>29 rodzin ćwiczeń z 13 działów. To częściowe pokrycie poziomu podstawowego — bez deklaracji pełnego przygotowania do matury.</p>
    {error&&<p role="alert">{error}</p>}{message&&<p role="status">{message}</p>}
    <label>Uczeń <select value={student} disabled={busy} onChange={e=>void selectStudent(e.target.value)}><option value="">Wybierz profil</option>{students.map(s=><option value={s.id} key={s.id}>{s.pseudonym}</option>)}</select></label>
    <p><small>Lista obejmuje pierwsze 50 profili. Profil utworzysz w zakładce Uczniowie; konto do logowania tworzy operator.</small></p>
    {catalog&&data&&<><fieldset disabled={busy}><legend>Udostępnione tematy</legend>
      {catalog.skills.map(s=><div key={s.id}><label><input type="checkbox" checked={skills.includes(s.id)} onChange={e=>{setSkills(e.target.checked?[...skills,s.id]:skills.filter(k=>k!==s.id));setReview(false);}}/>{s.area_id}. {s.title}</label>
        <details><summary>Sprawdź przykład i wskazówki</summary><p>{s.sample.statement}</p><p>{s.sample.answer_format}</p><ol>{s.hints.map((h,i)=><li key={i}>{h}</li>)}</ol><p>{s.solution}</p></details></div>)}
    </fieldset><fieldset disabled={busy}><legend>Płatne podpowiedzi AI</legend><p>0 zł wyłącza płatne wskazówki dla ucznia. Obowiązują również dotychczasowe limity całej aplikacji i maksymalnie 2 wywołania w sesji. AI wybiera ze sprawdzonych wskazówek; nie ocenia odpowiedzi.</p>
      <label>Limit na sesję (zł) <input inputMode="decimal" value={sessionBudget} onChange={e=>{setSessionBudget(e.target.value);setReview(false);}}/></label>{" "}
      <label>Limit miesięczny ucznia (zł) <input inputMode="decimal" value={monthBudget} onChange={e=>{setMonthBudget(e.target.value);setReview(false);}}/></label>
    </fieldset><label><input type="checkbox" checked={review} onChange={e=>setReview(e.target.checked)}/>Sprawdziłem wybrane rodziny zadań i wskazówki, zatwierdzam ich udostępnienie oraz wskazane limity AI.</label>{" "}<button disabled={busy||!review} onClick={()=>void save()}>Zapisz program</button>
      <h2>Postępy</h2><p>Samodzielny sukces oznacza poprawną pierwszą odpowiedź bez wskazówek; nie jest oceną całego działu.</p><ul>{catalog.skills.filter(s=>data.progress[s.id]?.attempted).map(s=><li key={s.id}>{s.title}: {data.progress[s.id].independent} samodzielnych, {data.progress[s.id].correct} poprawnych, {data.progress[s.id].attempted} zakończonych ćwiczeń</li>)}</ul>
      <h2>Ostatnie sesje</h2>{data.sessions.map(s=><details key={s.id}><summary>{new Date(s.created_at).toLocaleString("pl-PL")} — {s.status}</summary><ul>{s.summary.map((t,i)=><li key={i}>{t.title}: {gradeLabel[t.grade]}{t.assisted?" (ze wskazówką)":""}</li>)}</ul></details>)}
      <h2>Rejestr podpowiedzi AI</h2><p>Niepewne i oczekujące wywołania zachowują rezerwację kosztu i blokują dalsze płatne wskazówki do sprawdzenia.</p><ul>{data.calls.map(c=><li key={c.id}>{new Date(c.created_at).toLocaleString("pl-PL")}: {c.state}, {(c.counted_grosz/100).toFixed(2)} zł</li>)}</ul>
      <button disabled={busy} onClick={()=>void selectStudent(student)}>Odśwież program i postępy</button>
    </>}
  </section>;
}
