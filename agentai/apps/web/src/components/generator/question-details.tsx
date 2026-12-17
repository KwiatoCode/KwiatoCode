import type { Question } from "@/lib/question-contract";
import type { CurriculumQuestion } from "@/lib/curriculum-contract";
import type { ExamQuestion } from "@/lib/exam-contract";
import styles from "./generator.module.css";

export function QuestionDetails({ question }: { question: Question | CurriculumQuestion | ExamQuestion }) {
  const spec = question.verification_spec;
  return <details className={styles.metadata}>
    <summary>Format i dane zadania</summary>
    <dl className={styles.facts}>
      <dt>Format</dt><dd>{question.schema_version}</dd>
      <dt>Identyfikator</dt><dd><code>{question.id}</code></dd>
      <dt>Poziom / odpowiedź</dt><dd>{question.difficulty} / {{ SHORT: "krótka odpowiedź", CHOICE: "wybór ABCD", TRUE_FALSE: "prawda / fałsz", OPEN: "otwarte" }[question.answer_type]}</dd>
      <dt>Umiejętność wewnętrzna</dt><dd>{question.skill_ids[0]}</dd>
      <dt>Założenia</dt><dd>{question.assumptions.join("; ") || "Podane w treści zadania"}</dd>
      {spec.kind === "LINEAR_EQUATION" ? <><dt>Dane równania ax + b = c</dt><dd>a = {spec.a}, b = {spec.b}, c = {spec.c}</dd></> :
        <><dt>Temat / wariant</dt><dd>{spec.skill} · {spec.seed}</dd><dt>Dane zadania</dt><dd>{Object.entries(spec.parameters).map(([key, value]) => `${key} = ${value}`).join(", ")}</dd></>}
      <dt>Pochodzenie</dt><dd>{question.source_kind === "ORIGINAL" ? `Autorski szablon ${question.template_version}` :
        "AI: równanie i odpowiedź. Lokalny kod: zapis, kroki rozwiązania i propozycja punktacji."}; bez mapowania do CKE.</dd>
      {question.source_kind === "GENERATED" && <><dt>Próba źródłowa</dt><dd><code>{question.source_refs[0]}</code></dd></>}
      <dt>Status surowego szkicu</dt><dd>Wymaga przeglądu. Wynik walidatora jest w osobnym raporcie powyżej.</dd>
    </dl>
    <p className={styles.hint}>Poprawny format nie potwierdza poprawności rozwiązania. To dane wejściowe walidatora, nie jego wynik.</p>
  </details>;
}
