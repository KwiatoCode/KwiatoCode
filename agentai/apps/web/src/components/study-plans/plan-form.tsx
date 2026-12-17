"use client";
import { useRef, useState } from "react";
import type { StudentRead } from "@/lib/students-contract";
import type { PlanCreate, PlanRead } from "@/lib/study-plan-contract";
import { isPlanCreate } from "@/lib/study-plan-validate";
import { savePlan } from "@/lib/study-plan-client";
import styles from "./plans.module.css";
export function PlanForm({ student, onSaved }: { student: StudentRead; onSaved: (p: PlanRead) => void }) {
  const [start, setStart] = useState(() => (() => { const p = new Intl.DateTimeFormat("en", { timeZone: "Europe/Warsaw", year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(new Date()); return ["year", "month", "day"].map((key) => p.find((v) => v.type === key)?.value).join("-"); })());
  const [weeks, setWeeks] = useState(2), [minutes, setMinutes] = useState(60), [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState(false), [locked, setLocked] = useState(false), [message, setMessage] = useState("");
  const pending = useRef<PlanCreate | null>(null), sending = useRef(false);
  async function submit(e: React.FormEvent) {
    e.preventDefault(); if (sending.current) return;
    const request = pending.current ?? { request_id: crypto.randomUUID(), student_id: student.id, start_date: start, weeks, minutes_per_week: minutes, confirmed };
    if (!isPlanCreate(request)) { setMessage("Sprawdź datę, tygodnie, czas i potwierdzenie."); return; }
    pending.current = request; sending.current = true; setBusy(true); setLocked(true); setMessage("");
    try { const saved = await savePlan(request); onSaved(saved); pending.current = null; setLocked(false); setConfirmed(false); setMessage("Zapisano plan w historii poniżej."); }
    catch { setMessage("Zapis niepotwierdzony. Pola są zablokowane: ponów ten sam zapis. Po F5 najpierw sprawdź historię."); }
    finally { sending.current = false; setBusy(false); }
  }
  return <form className={styles.card} onSubmit={submit}>
    <h2>Nowy plan powtórek — {student.pseudonym}</h2>
    <p>Równania P0/P1, 3 sesje w każdym 7-dniowym bloku: w dniu startu, 2 i 5 dni później. To propozycja, nie pełny plan do matury.</p>
    <fieldset disabled={locked || busy} className={styles.fields}>
      <label>Data rozpoczęcia<input type="date" min="2000-01-01" max="2099-12-31" required value={start} onChange={(e) => setStart(e.target.value)} /></label>
      <label>Liczba tygodni<select value={weeks} onChange={(e) => setWeeks(Number(e.target.value))}>{[1,2,3,4].map((n) => <option key={n}>{n}</option>)}</select></label>
      <label>Minuty tygodniowo na równania<input type="number" min={15} max={180} required value={minutes} onChange={(e) => setMinutes(Number(e.target.value))} /></label>
      <label className={styles.consent}><input type="checkbox" checked={confirmed} onChange={(e) => setConfirmed(e.target.checked)} />Potwierdzam profil, daty i zapis propozycji planu.</label>
    </fieldset>
    <p>W profilu: {student.study_minutes_per_week} min nauki tygodniowo. Początkowe 60 minut w formularzu to propozycja do zmiany, nie limit pobrany z profilu.</p>
    {minutes > student.study_minutes_per_week && <p className={styles.notice}>Wybrano więcej czasu niż w profilu. Sprawdź realną dostępność ucznia.</p>}
    <button type="submit" className="button primary" disabled={busy || !confirmed}>{busy ? "Zapisuję…" : locked ? "Ponów ten sam zapis — bez AI" : "Utwórz i zapisz plan — bez AI"}</button>
    <p role="status">{message}</p><p className={styles.note}>Brak automatycznego zapisu. Po niepotwierdzonym zapisie nie twórz nowego planu bez sprawdzenia historii. Powtórzone zadania w ocenach liczą się jako kolejne próby.</p>
  </form>;
}
