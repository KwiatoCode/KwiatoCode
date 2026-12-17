import type { Question } from "@/lib/question-contract";
import type { CurriculumQuestion } from "@/lib/curriculum-contract";
import type { ExamQuestion } from "@/lib/exam-contract";
import styles from "./editor.module.css";

type Props = { question: Question | CurriculumQuestion | ExamQuestion; disabled: boolean; canRemove: boolean;
  onEdit: (question: Question | CurriculumQuestion | ExamQuestion, answer: string, steps: string[]) => void;
  onRemove: (id: string) => void; onReplace: (id: string) => Promise<void> };
export function QuestionEditor({ question: q, disabled, canRemove, onEdit, onRemove, onReplace }: Props) {
  return <fieldset className={styles.question} disabled={disabled}>
    <legend>Zadanie {q.number}</legend>
    <p className={styles.equation}>{q.statement}</p>
    <p className={styles.note}>Treść i dane zadania są tylko do odczytu. „Wymień zadanie” dobierze nowy wariant tego samego tematu.</p>
    <label className={styles.field}>Odpowiedź — zadanie {q.number}
      <input value={q.answer} maxLength={q.schema_version === "question-v1" ? 80 : 300} required onChange={(e) => onEdit(q, e.target.value, q.solution_steps)} />
    </label>
    {q.solution_steps.map((step, i) => <label className={styles.field} key={i}>
      Krok {i + 1} — zadanie {q.number}
      <textarea value={step} maxLength={q.schema_version === "question-v1" ? 250 : 1500} required rows={2}
        onChange={(e) => onEdit(q, q.answer, q.solution_steps.map((s, index) => index === i ? e.target.value : s))} />
    </label>)}
    <div className={styles.actions}>
      <button type="button" className="button secondary" disabled={q.solution_steps.length >= 5}
        onClick={() => onEdit(q, q.answer, [...q.solution_steps, ""])}>Dodaj krok</button>
      <button type="button" className="button secondary" disabled={q.solution_steps.length <= 1}
        onClick={() => onEdit(q, q.answer, q.solution_steps.slice(0, -1))}>Usuń ostatni krok</button>
      <button type="button" className="button secondary" onClick={() => void onReplace(q.id)}>Wymień zadanie {q.number}</button>
      <button type="button" className="button secondary" disabled={!canRemove} onClick={() => onRemove(q.id)}>Usuń zadanie {q.number}</button>
    </div>
  </fieldset>;
}
