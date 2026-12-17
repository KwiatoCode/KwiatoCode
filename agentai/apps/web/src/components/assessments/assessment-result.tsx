import type { AssessmentRead } from "@/lib/assessment-contract";
import { assistanceLabels, errorLabels, gradeLabels, skillLabels } from "@/lib/assessment-labels";
import styles from "./assessments.module.css";
export function AssessmentResult({ value }: { value: AssessmentRead }) {
  return <article className={`panel ${styles.card}`}>
    <p className="eyebrow">ZAPISANY WYNIK · ODPOWIEDZI KOŃCOWE</p>
    <h2>{value.student_pseudonym}</h2>
    <p className={styles.note}>{new Date(value.created_at).toLocaleString("pl-PL", { timeZone: "Europe/Warsaw" })} · {value.material_title}</p>
    {value.report.skills.map((skill) => <section key={skill.skill_id}>
      <h3>{skillLabels[skill.skill_id]}</h3>
      <div className={styles.stats}><strong>Poprawne: {skill.correct}/{skill.total}</strong>
        <span>Błędne: {skill.incorrect}</span><span>Bez odpowiedzi: {skill.unanswered}</span>
        <span>Zapis do sprawdzenia: {skill.unrecognized}</span><span>Poprawne samodzielnie: {skill.independent_correct}</span>
      </div>
    </section>)}
    <p className={styles.note}>To opis tego zestawu, nie prognoza matury ani pełna diagnoza umiejętności. Każda odpowiedź liczy się raz; nie oceniamy rozumowania ani częściowych punktów CKE. „Zapis do sprawdzenia” nie oznacza błędu matematycznego.</p>
    <details><summary>Odpowiedzi, czas i obserwacje korepetytora</summary>
      <ol className={styles.results}>{value.report.items.map((item) => <li className={styles.result} key={item.question_id}>
        <strong className={styles.statement}>{item.number}. {item.statement}</strong><p>Uczeń: {item.answer || "—"} · <strong>{gradeLabels[item.grade]}</strong></p>
        <p>Poprawny wynik: {item.expected_answer}</p>
        <p className={styles.note}>{assistanceLabels[item.assistance]} · Czas: {item.seconds === null ? "nie odnotowano" : `${item.seconds} s`} · Kategoria: {errorLabels[item.error_kind]}</p>
      </li>)}</ol>
    </details>
    <p className={styles.note}>ID oceny: {value.id}. Dane i obserwacje zachowane z chwili zapisu.</p>
  </article>;
}
