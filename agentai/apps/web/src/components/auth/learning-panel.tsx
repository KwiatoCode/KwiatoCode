"use client";
import {MathText,TaskStatement} from "@/components/math/math-text";
import { useCallback,useEffect,useState } from "react";
import { type Dashboard,type LearningSession,gradeLabel } from "@/lib/learning";
import { navigateAfterAuth } from "./navigation";
async function request(path:string,body?:unknown):Promise<unknown>{
  const result=await fetch(`/api/learning/${path}`,{method:body?"POST":"GET",headers:body?{"Content-Type":"application/json"}:{},body:body?JSON.stringify(body):undefined,cache:"no-store"});
  if(result.status===401){navigateAfterAuth("/logowanie");throw new Error("Zaloguj się ponownie.");}
  const data=await result.json(); if(!result.ok)throw new Error(data.detail??"Nie zapisano operacji.");return data;
}
export function LearningPanel(){
  const [home,setHome]=useState<Dashboard|null>(null),[session,setSession]=useState<LearningSession|null>(null);
  const [skill,setSkill]=useState("AUTO"),[answer,setAnswer]=useState(""),[error,setError]=useState(""),[busy,setBusy]=useState(false);
  const reload=useCallback(async()=>{const data=await request("home") as Dashboard;setHome(data);setSession(data.sessions.find(s=>s.status==="ACTIVE")??null);},[]);
  useEffect(()=>{let active=true;void request("home").then(value=>{if(active){const data=value as Dashboard;setHome(data);setSession(data.sessions.find(s=>s.status==="ACTIVE")??null);}}).catch(e=>{if(active)setError(e.message);});return()=>{active=false;};},[]);
  async function operation(action:string){if(!session)return;setBusy(true);setError("");try{
    const data=await request(`sessions/${session.id}/actions`,{request_id:crypto.randomUUID(),version:session.version,action,answer:action==="answer"?answer:""}) as LearningSession;
    setSession(data);if(action==="answer")setAnswer("");
  }catch(e){setError(e instanceof Error?e.message:"Nie potwierdzono zapisu. Odśwież stan przed kolejną próbą.");}finally{setBusy(false);}}
  return <section className="panel learning-panel"><h2>Sesja nauki</h2><p>Pięć ćwiczeń, stopniowane wskazówki i zapis postępów. Możesz odświeżyć stronę i wrócić do sesji.</p>
    {error&&<p role="alert">{error}</p>}
    <button type="button" disabled={busy} onClick={()=>{setError("");void reload().catch(e=>setError(e.message));}}>Odśwież stan nauki</button>
    {!home&&!error&&<p>Wczytywanie programu…</p>}
    {home&&!session&&<><p>{home.skills.length?"Wybierz temat lub pozwól dobrać ćwiczenia na podstawie poprzednich odpowiedzi.":"Nauczyciel musi najpierw udostępnić program nauki."}</p>
      <label>Temat <select value={skill} onChange={e=>setSkill(e.target.value)} disabled={busy}><option value="AUTO">Dobierz automatycznie</option>{home.skills.map(s=><option key={s.id} value={s.id}>{s.title}</option>)}</select></label>{" "}
      <button disabled={busy||!home.skills.length} onClick={async()=>{setBusy(true);setError("");try{setSession(await request("sessions",{request_id:crypto.randomUUID(),skill}) as LearningSession);}catch(e){setError((e as Error).message);}finally{setBusy(false);}}}>Rozpocznij naukę</button></>}
    {session&&<article aria-live="polite"><h3>Zadanie {session.number} z {session.total}: {session.task.title}</h3>
      <TaskStatement className="learning-question" text={session.task.statement}/><p>{session.task.answer_format}</p>
      {session.task.answers.map((a,i)=><p key={i}>Twoja odpowiedź: {a.text} — {gradeLabel[a.grade]}</p>)}
      {session.task.hints.length>0&&<ol>{session.task.hints.map((hint,i)=><li key={i}><MathText text={hint}/></li>)}</ol>}
      {session.status==="ACTIVE"&&!session.task.finished&&<form onSubmit={e=>{e.preventDefault();void operation("answer");}}><label>Twoja odpowiedź <input value={answer} onChange={e=>setAnswer(e.target.value)} maxLength={300} disabled={busy||!!session.ai_pending} autoComplete="off" /></label>{" "}
        <button disabled={busy||!!session.ai_pending||!answer.trim()}>Sprawdź odpowiedź</button>{" "}
        <button type="button" disabled={busy||!!session.ai_pending||session.task.hints.length>=3} onClick={()=>void operation("hint")}>Wskazówka</button>{" "}
        {home?.ai_enabled&&<button type="button" disabled={busy||!!session.ai_pending||session.task.hints.length>=3} onClick={()=>void operation("ai_hint")}>Dobierz wskazówkę przez AI</button>}{" "}
        <button type="button" disabled={busy||!!session.ai_pending} onClick={()=>void operation("skip")}>Pomiń i zobacz rozwiązanie</button>
      </form>}
      {session.ai_pending&&<p>Trwa rozliczanie podpowiedzi AI. Odśwież stan za chwilę. Nie uruchamiamy automatycznej ponownej płatnej próby.</p>}
      {session.ai_status && ["FAILED","UNKNOWN","OVERRUN"].includes(session.ai_status) && <p role="status">Nie uzyskano zatwierdzonej podpowiedzi AI. Próba została zapisana w rejestrze kosztów. Możesz użyć zwykłej wskazówki.</p>}
      {session.task.solution&&<div><h4>Rozwiązanie</h4><p><MathText text={session.task.solution}/></p></div>}
      {session.status==="ACTIVE"&&session.task.finished&&<button disabled={busy} onClick={()=>void operation("next")}>{session.number===session.total?"Zakończ i podsumuj":"Kolejne zadanie"}</button>}{" "}
      {session.status==="ACTIVE"?<button disabled={busy} onClick={()=>void operation("stop")}>Zakończ sesję teraz</button>:<><h3>Podsumowanie sesji</h3><ul>{session.summary.map((s,i)=><li key={i}>{s.title}: {gradeLabel[s.grade]}{s.assisted?" (ze wskazówką)":""}</li>)}</ul><button onClick={()=>{setSession(null);void reload().catch(e=>setError(e.message));}}>Wróć do programu</button></>}
    </article>}
    {home&&<details><summary>Postępy i ostatnie sesje</summary><p>To wyniki ćwiczeń, a nie przewidywany wynik matury. Widok obejmuje ostatnie 200 sesji.</p>
      <ul>{home.skills.map(s=>{const p=home.progress[s.id];return <li key={s.id}>{s.title}: {p?.independent??0} samodzielnych poprawnych z {p?.attempted??0} zakończonych ćwiczeń</li>;})}</ul>
      <ul>{home.sessions.map(s=><li key={s.id}><button onClick={()=>setSession(s)}>{new Date(s.created_at).toLocaleString("pl-PL")} — {s.status==="ACTIVE"?"Wznów":"Zobacz podsumowanie"}</button></li>)}</ul>
    </details>}
    <p><small>Program udostępniony przez nauczyciela obejmuje wybrane typy ćwiczeń. Nie obejmuje jeszcze wszystkich wymagań matury podstawowej. Wskazówki standardowe działają bez płatnego AI.</small></p>
  </section>;
}
