"use client";
import Link from "next/link";
import {useEffect,useState} from "react";
import {isWorkList,workState,type WorkList} from "@/lib/cke-work";
import {workRead} from "./api";
import styles from "./work.module.css";
export function WorkListPanel({teacher=false}:{teacher?:boolean}){
 const [data,setData]=useState<WorkList|null>(null),[state,setState]=useState(""),[offset,setOffset]=useState(0),[error,setError]=useState(""),[reload,setReload]=useState(0);
 useEffect(()=>{const c=new AbortController();void(async()=>{try{const v=await workRead(`${teacher?"teacher":"learner"}/assignments?offset=${offset}&state=${state}`,{signal:c.signal});if(!isWorkList(v))throw Error("Nieprawidłowa lista zestawów.");setData(v);}catch(e){if(!c.signal.aborted)setError(e instanceof Error?e.message:"Błąd odczytu.");}})();return()=>c.abort();},[teacher,state,offset,reload]);
 function change(value:string){setState(value);setOffset(0);setData(null);setError("");}
 return <section className={styles.workspace} aria-label={teacher?"Przydzielone prace uczniów":"Twoje zestawy CKE"}>
 <div className={styles.workHead}><div><p className="eyebrow">ORYGINALNE ZADANIA CKE</p><h2>{teacher?"Prace uczniów":"Twoje zestawy"}</h2></div><div className={styles.filters}><label>Status zestawów<select aria-label="Status zestawów" value={state} onChange={e=>change(e.target.value)}><option value="">Wszystkie</option>{Object.entries(workState).map(([k,label])=><option key={k} value={k}>{label}</option>)}</select></label><button className="button secondary" onClick={()=>{setError("");setReload(n=>n+1);}}>Odśwież listę</button></div></div>
 {error&&<p className={styles.error} role="alert">{error}</p>}
 {!data&&!error&&<p role="status">Odczyt przydzielonych zestawów…</p>}
 {data&&<p role="status" className={styles.meta}>Zestawy: {data.total}</p>}
 {data?.total===0&&<div className={`panel ${styles.card}`}><h3>{teacher?"Brak prac w tym widoku":"Tutaj pojawi się zestaw od nauczyciela"}</h3><p className={styles.meta}>{teacher?"Otwórz zatwierdzony zestaw w banku i wybierz Przypisz uczniowi.":"Po otrzymaniu zestawu możesz zapisywać odpowiedzi i wracać do pracy. Ćwiczenia z programu nauki znajdziesz niżej."}</p>{teacher&&<Link className="button primary" href="/bank-cke">Przejdź do banku CKE</Link>}</div>}
 <div className={styles.grid}>{data?.items.map(s=><article className={`panel ${styles.card}`} key={s.id}><span className="badge">{workState[s.state]}</span>{s.student_label&&<p className={styles.meta}>Uczeń: {s.student_label}</p>}<h3>{s.title}</h3><p className={styles.meta}>{s.answered_count}/{s.task_count} zapisanych odpowiedzi{s.due_date?` · termin ${new Date(s.due_date).toLocaleDateString("pl-PL")}`:""}</p><progress className={styles.progress} max={s.task_count} value={s.answered_count} aria-label="Zapisane odpowiedzi"/>{s.points!==null&&<p className={styles.score}>{s.points} / {s.max_points} pkt</p>}<div className={styles.actions}><Link className="button primary" href={`${teacher?"/prace-cke":"/nauka/zestawy"}/${s.id}`}>{teacher?s.state==="SUBMITTED"?"Oceń pracę":"Otwórz pracę":s.state==="GRADED"?"Zobacz wynik":s.state==="SUBMITTED"?"Zobacz oddaną pracę":"Pracuj nad zestawem"}</Link></div></article>)}</div>
 {data&&data.total>20&&<div className={styles.pagination}><button className="button secondary" disabled={!offset} onClick={()=>{setOffset(n=>n-20);setData(null);}}>Poprzednie prace</button><span>{offset+1}–{Math.min(offset+20,data.total)} z {data.total}</span><button className="button secondary" disabled={offset+20>=data.total} onClick={()=>{setOffset(n=>n+20);setData(null);}}>Następne prace</button></div>}
 </section>;
}
