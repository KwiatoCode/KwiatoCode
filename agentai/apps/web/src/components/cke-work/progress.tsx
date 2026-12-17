"use client";
import Link from "next/link";
import {useEffect,useState} from "react";
import {isWorkProgress,type WorkProgress,workState} from "@/lib/cke-work";
import {workRead} from "./api";
import styles from "./work.module.css";
export function WorkProgressPanel({student}:{student?:string}){
 const [data,setData]=useState<WorkProgress|null>(null),[error,setError]=useState("");
 useEffect(()=>{const c=new AbortController();void(async()=>{try{const v=await workRead(student?`teacher/students/${student}/progress`:"learner/progress",{signal:c.signal});if(!isWorkProgress(v))throw Error("Nie potwierdzono wyników.");setData(v);}catch(e){if(!c.signal.aborted)setError(e instanceof Error?e.message:"Błąd postępów.");}})();return()=>c.abort();},[student]);
 if(error)return <p role="alert" className={styles.error}>{error}</p>;
 if(!data)return <p role="status">Odczyt wyników i powtórek…</p>;
 return <section className={styles.workspace} aria-label="Wyniki i powtórki CKE"><div className={styles.stats}>{Object.entries(workState).map(([k,label])=><div className={`panel ${styles.stat}`} key={k}><strong>{data.totals[k as keyof typeof data.totals]}</strong><span>{label}</span></div>)}</div>
 <div className={styles.grid}><div className={`panel ${styles.card}`}><p className="eyebrow">MAŁY KROK NA JUTRO</p><h2>Plan powtórek</h2>{!data.plan.length?<p className={styles.meta}>Po ocenie pierwszej pracy pojawią się tematy wymagające powtórki. Gdy wszystkie punkty są zdobyte, nie dopisujemy zaległości.</p>:data.plan.map(p=><article className={styles.grade} key={p.topic}><h3>{p.topic}</h3><p className={styles.meta}>{new Date(p.due_date).toLocaleDateString("pl-PL")} · {p.points}/{p.max_points} pkt w ocenionych zadaniach</p><p className={styles.meta}>{p.instruction}</p><Link className={styles.link} href={`${student?"/prace-cke":"/nauka/zestawy"}/${p.assignment_id}?zadanie=${p.task_id}`}>Powtórz wskazane zadanie</Link></article>)}</div>
 <div className={`panel ${styles.card}`}><p className="eyebrow">OCENY NAUCZYCIELA</p><h2>Wyniki według tematów</h2>{!data.topics.length&&<p className={styles.meta}>Jeszcze nie ma ocenionych zadań CKE.</p>}{data.topics.map(t=><div className={styles.grade} key={t.topic}><strong>{t.topic}</strong><p className={styles.meta}>{t.points}/{t.max_points} pkt · {t.tasks} zadań · {t.assisted} ze wskazówką</p><progress className={styles.progress} value={t.points} max={t.max_points} aria-label={`Punkty: ${t.topic}`}/></div>)}<p className={styles.meta}>Podsumowanie ostatnich {data.sample_size} przydziałów (maks. 200). To wynik wykonanych prac, nie prognoza matury. Zadanie z kilkoma tematami jest uwzględniane w każdym z nich.</p></div></div></section>;
}
