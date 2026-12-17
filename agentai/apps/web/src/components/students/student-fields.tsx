import { studentBounds } from "@/lib/students-contract";
import styles from "./students.module.css";

const numbers = [
  { name: "exam_year", label: "Rok matury", initial: new Date().getUTCFullYear() + 1 },
  { name: "target_percent", label: "Cel na maturze (%)", initial: 60 },
  { name: "lessons_per_week", label: "Lekcje w tygodniu", initial: 1 },
  { name: "study_minutes_per_week", label: "Samodzielna nauka (min/tydzień)", initial: 120 },
] as const;

export function StudentFields() {
  return <>
    <label className={styles.field} htmlFor="student-pseudonym">Pseudonim ucznia
      <input id="student-pseudonym" name="pseudonym" required maxLength={80}
        placeholder="np. Uczeń 01" autoComplete="off" aria-describedby="pseudonym-help" />
      <small id="pseudonym-help">Bez nazwiska, telefonu i danych szkoły.</small>
    </label>
    <div className={styles.fields}>
      {numbers.map(({ name, label, initial }) => <label key={name} className={styles.field} htmlFor={`student-${name}`}>
        {label}<input id={`student-${name}`} name={name} type="number" required step={1}
          min={studentBounds[name].minimum} max={studentBounds[name].maximum} defaultValue={initial} />
      </label>)}
    </div>
  </>;
}
