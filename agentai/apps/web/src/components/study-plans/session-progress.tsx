"use client";
import type { PlanRead } from "@/lib/study-plan-contract";
import { progressCounts, sessionStatuses, statusLabels } from "@/lib/plan-progress-validate";
import { useSessionProgress } from "./use-session-progress";
import styles from "./sessions.module.css";
const actions = { PLANNED: "Przywróć do zrobienia", DONE: "Oznacz jako wykonaną", SKIPPED: "Oznacz jako pominiętą" };
export function SessionProgress({ plan }: { plan: PlanRead }) {
  const state = useSessionProgress(plan), p = state.data, counts = p ? progressCounts(p) : null;
  return <section className={styles.section} aria-label="Realizacja sesji">
    <h3>Realizacja sesji — obserwacje korepetytora</h3>
    <p>Kliknięcie przycisku zapisuje wybrany status. Nie zmienia terminów, materiałów ani ocen i nie oznacza opanowania umiejętności.</p>
    <button type="button" className="button secondary" disabled={state.busy || state.locked} onClick={state.load}>
      {p ? "Odśwież statusy sesji — bez AI" : "Odczytaj statusy sesji — bez AI"}</button>
    {state.busy && <p role="status">Oczekiwanie na potwierdzenie…</p>}
    {state.error && <p role="alert" className={styles.error}>{state.error}</p>}
    {state.message && <p role="status">{state.message}</p>}
    {state.locked && <button type="button" className="button secondary" disabled={state.busy} onClick={() => state.save()}>Sprawdź / ponów ten sam zapis</button>}
    {p && counts && <><p className={styles.counts}>Wykonane: {counts.done}/{p.sessions.length} · pominięte: {counts.skipped} · do zrobienia: {counts.planned}</p>
      <ul className={styles.list}>{p.sessions.map((s, i) => <li key={s.number}>
        <div><strong>Sesja {s.number} · {plan.content.sessions[i].date.split("-").reverse().join(".")}</strong>
          <span className={styles.badge}>{statusLabels[s.status]}</span>
          <small>{s.marked_at ? `Oznaczono: ${new Date(s.marked_at).toLocaleString("pl-PL", { timeZone: "Europe/Warsaw" })}` : "Brak oznaczenia korepetytora."}</small></div>
        <div className={styles.actions}>{sessionStatuses.filter((v) => v !== s.status).map((v) =>
          <button key={v} type="button" className="button secondary" disabled={state.busy || state.locked}
            aria-label={`${actions[v]} — sesja ${s.number}`} onClick={() => state.save(s.number, v)}>{actions[v]}</button>)}</div>
      </li>)}</ul>
      <p className={styles.note}>To stan z ostatniego odczytu, nie podgląd na żywo. Wersja zapisu: {p.revision}. Czas oznaczenia nie jest faktycznym czasem wykonania. Pominięta sesja nie liczy się jako wykonana.</p></>}
    <p className={styles.note}>Po F5 ponownie odczytaj statusy. Przekroczenie terminu nie zmienia ich automatycznie. Pomyłkę poprawisz przyciskiem „Przywróć do zrobienia”.</p>
  </section>;
}
