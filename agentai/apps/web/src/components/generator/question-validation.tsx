import type { QuestionResult } from "@/lib/validation-contract";
import styles from "./validation.module.css";

const labels = { VERIFIED: "Sprawdzone matematycznie", REQUIRES_REVIEW: "Wymaga ręcznego sprawdzenia", REJECTED: "Wykryto błąd" };
const checks = { STATEMENT: "Treść", DOMAIN: "Dziedzina", ANSWER: "Wynik", SUBSTITUTION: "Podstawienie", STEPS: "Kroki rozwiązania", RUBRIC: "Punktacja szablonu" };
const resultLabels = { PASSED: "OK", FAILED: "BŁĄD", UNSUPPORTED: "DO PRZEGLĄDU" };
export function QuestionValidation({ result }: { result?: QuestionResult }) {
  if (!result) return <p className={styles.note}>Walidacja: brak aktualnego wyniku.</p>;
  return <div className={styles.result}>
    <p className={result.status === "VERIFIED" ? styles.success : result.status === "REJECTED" ? styles.error : styles.warning}>
      <strong>{labels[result.status]}</strong> · {result.status}</p>
    <details><summary>Szczegóły niezależnego sprawdzenia</summary>
      <p className={styles.answer}>Wynik obliczony przez walidator: <strong>{result.computed_answer}</strong></p>
      <ul>{result.checks.map((check) => <li key={check.code}>
        <strong>{checks[check.code]}: {resultLabels[check.status]}.</strong> {check.detail}
      </li>)}</ul>
      <p className={styles.hash}>SHA-256 treści: <code>{result.content_hash}</code></p>
    </details>
  </div>;
}
