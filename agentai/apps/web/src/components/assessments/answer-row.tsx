import type { StudentAnswer } from "@/lib/assessment-contract";
import { assistanceLabels, errorLabels } from "@/lib/assessment-labels";
import styles from "./assessments.module.css";
type Props = { number: number; statement: string; answerType: "SHORT" | "CHOICE" | "TRUE_FALSE" | "OPEN"; value: StudentAnswer; disabled: boolean; change: (value: StudentAnswer) => void };
export function AnswerRow({ number, statement, answerType, value, disabled, change }: Props) {
  return <fieldset className={styles.question} disabled={disabled}>
    <legend>Zadanie {number}</legend><strong className={styles.statement}>{statement}</strong>
    <div className={styles.fields}>
      <label className={styles.field}>Odpowiedź ucznia (puste = brak odpowiedzi)
        {answerType === "CHOICE" ? <select aria-label={`Odpowiedź ucznia — zadanie ${number}`} value={value.answer} onChange={(e) => change({ ...value, answer: e.target.value })}>
          <option value="">Brak odpowiedzi</option>{["A", "B", "C", "D"].map((option) => <option key={option} value={option}>{option}</option>)}
        </select> : <input aria-label={`Odpowiedź ucznia — zadanie ${number}`} aria-describedby={answerType === "OPEN" ? `answer-help-${number}` : undefined} value={value.answer} maxLength={300} placeholder={answerType === "TRUE_FALSE" ? "Np. P;F — zgodnie z kolejnością zdań" : "Końcowy wynik zgodnie z formatem zadania"} autoComplete="off" onChange={(e) => change({ ...value, answer: e.target.value })} />}
      </label>
      {answerType === "OPEN" && <p id={`answer-help-${number}`} className={styles.note}>Wpisz sam wynik bez jednostek. Kilka liczb oddziel średnikiem, w kolejności z polecenia; ułamki np. 3/4. Automatyczne sprawdzenie dotyczy tylko wyniku. Punkty za rozumowanie ocenia nauczyciel.</p>}
      <label className={styles.field}>Samodzielność — Twoja obserwacja
        <select value={value.assistance} onChange={(e) => change({ ...value, assistance: e.target.value as StudentAnswer["assistance"] })}>
          {Object.entries(assistanceLabels).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
        </select>
      </label>
      <label className={styles.field}>Czas w sekundach (opcjonalnie)
        <input type="number" min={0} max={86400} step={1} value={value.seconds ?? ""} onChange={(e) => change({ ...value, seconds: e.target.value === "" ? null : Number(e.target.value) })} />
      </label>
      <label className={styles.field}>Kategoria błędu — Twoja ocena, nie diagnoza AI
        <select value={value.error_kind} onChange={(e) => change({ ...value, error_kind: e.target.value as StudentAnswer["error_kind"] })}>
          {Object.entries(errorLabels).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
        </select>
      </label>
    </div>
  </fieldset>;
}
