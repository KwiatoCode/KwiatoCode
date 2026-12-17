"use client";
import {PageReader} from "@/components/math/page-reader";
import {useState} from "react";
import type {BankDoc,BankTask} from "@/lib/cke-bank";
import styles from "./bank.module.css";
export function TaskPreview({task,documents,onClose}:{task:BankTask;documents:BankDoc[];onClose:()=>void}){
 const original=documents.find(d=>d.id===task.document_id)!;
 const [doc,setDoc]=useState(original),[page,setPage]=useState(task.page_start);
 const count=doc.page_count??doc.pages?.length??0;
 function change(next:number){setPage(Math.max(1,Math.min(count,next)));}
 function select(next:BankDoc){setDoc(next);setPage(next.id===original.id?task.page_start:1);}
 return <section className={`panel ${styles.preview}`} aria-label="Podgląd zadania"><header><div><p className="eyebrow">ORYGINAŁ ZE ŹRÓDŁA</p><h2>Zadanie {task.number}</h2></div><button className="button secondary" onClick={onClose}>Zamknij podgląd</button></header><p className={styles.meta}>{doc.title}</p>
 <div className={styles.notice}>Oglądasz pełną stronę źródłową z zachowanymi wzorami i rysunkami. Może zawierać sąsiednie zadania. Sprawdź też poprzednią stronę: podpunkty mogą korzystać ze wspólnego wprowadzenia.</div>
 <div className={styles.actions}><button className="button secondary" aria-pressed={doc.id===original.id} onClick={()=>select(original)}>Arkusz zadań</button>{task.rules.map(id=>{const rule=documents.find(d=>d.id===id);return rule&&<button className="button secondary" key={id} aria-pressed={doc.id===id} onClick={()=>select(rule)}>Zasady oceniania{task.rules.length>1?` · ${rule.year}`:""}</button>;})}</div>
 {!task.rules.length&&<p className={styles.notice}>Do tego arkusza nie ma dopasowanego dokumentu zasad oceniania.</p>}
 {doc.kind==="ZASADY"&&<p className={styles.notice}>Wydanie nauczyciela: dokument zawiera odpowiedzi. Odszukaj numer zadania; strony rozwiązania nie są automatycznie rozpoznawane.</p>}
 <div className={styles.actions}><button className="button secondary" disabled={page<=1} onClick={()=>change(page-1)}>Poprzednia strona</button><label>Strona PDF <input className={styles.pageInput} aria-label="Strona PDF" type="number" min={1} max={count} value={page} onChange={e=>change(Number(e.target.value)||1)}/></label><span>z {count}</span><button className="button secondary" disabled={page>=count} onClick={()=>change(page+1)}>Następna strona</button></div>
 <PageReader key={doc.id+page} src={`/api/cke-bank/pages/${doc.id}/${page}`} alt={`${doc.title}, strona PDF ${page}`}/>
 <div className={styles.actions}><a className="button primary" href={`/api/cke-bank/files/${doc.id}`}>Pobierz oryginalny PDF</a><a className="button secondary" href={doc.source_url} target="_blank" rel="noopener noreferrer" referrerPolicy="no-referrer">Oficjalne źródło ↗</a></div>
 {doc.warnings.length>0&&<details><summary>Uwagi do metadanych źródła ({doc.warnings.length})</summary><ul className={styles.meta}>{doc.warnings.map((w,i)=><li key={i}>{w}</li>)}</ul></details>}
 </section>;
}
