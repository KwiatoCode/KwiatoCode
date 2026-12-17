import type { ProgressSkill } from "@/lib/progress-contract";
import { skillLabels } from "@/lib/assessment-labels";
import styles from "./progress.module.css";
export function ProgressSkillCard({ skill: s }: { skill: ProgressSkill }) {
  return <article className={`panel ${styles.skill}`}>
    <h3>{skillLabels[s.skill_id]}</h3>
    {s.total === 0 ? <p className={styles.note}>Brak danych z tej umiejętności.</p> : <>
      <strong className={styles.result}>Poprawne: {s.correct}/{s.total}</strong>
      <dl className={styles.facts}>
        <div><dt>Błędne</dt><dd>{s.incorrect}</dd></div>
        <div><dt>Brak odpowiedzi</dt><dd>{s.unanswered}</dd></div>
        <div><dt>Zapis do sprawdzenia</dt><dd>{s.unrecognized}</dd></div>
        <div><dt>Poprawne samodzielnie</dt><dd>{s.independent_correct}/{s.total}</dd></div>
      </dl>
      <h4>Odnotowana samodzielność</h4>
      <p>Samodzielnie: {s.independent} · Z podpowiedzią: {s.hinted} · Wspólnie: {s.guided} · Nie odnotowano: {s.assistance_unknown}</p>
      <h4>Odnotowany czas</h4>
      <p>{s.seconds_total === null ? "Nie odnotowano czasu." : `Łącznie ${s.seconds_total} s dla ${s.timed}/${s.total} odpowiedzi.`}</p>
      <p className={styles.note}>Brak pomiaru nie jest zerowym czasem. „Zapis do sprawdzenia” nie oznacza błędu matematycznego. Kategorie błędów pozostają Twoimi obserwacjami w szczegółach historii.</p>
    </>}
  </article>;
}
