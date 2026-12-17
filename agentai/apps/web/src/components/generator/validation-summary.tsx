import type { MathReport } from "@/lib/validation-contract";
import styles from "./validation.module.css";

type Props = { report: MathReport | null; busy: boolean; error: string; onValidate?: () => Promise<void>; approved?: boolean };
export function ValidationSummary({ report, busy, error, onValidate, approved = false }: Props) {
  const verified = report?.results.filter((q) => q.status === "VERIFIED").length ?? 0;
  const allCorrect = report?.status === "VERIFIED";
  return <section className={styles.box} aria-label="Walidacja matematyczna" aria-busy={busy}>
    <p className="eyebrow">03 / NIEZALEŻNE SPRAWDZENIE</p>
    <p role="status" className={styles.summary}>{busy ? "Sprawdzanie treści, odpowiedzi i kroków rozwiązania…" :
      report ? `${verified}/${report.results.length} zadań sprawdzonych matematycznie` : "Brak aktualnego raportu walidacji."}</p>
    {report && !allCorrect && <p className={styles.warning}>Zestaw zawiera błędy lub zadania wymagające ręcznego sprawdzenia. Zobacz szczegóły przy zadaniach.</p>}
    {error && <p role="alert" className={styles.error}>{error}</p>}
    <p className={styles.note}><strong>{approved ? "Decyzję korepetytora zapisano osobno powyżej." : "Materiał nadal wymaga Twojego zatwierdzenia."}</strong> Raport dotyczy matematyki zadań z obsługiwanego szablonu. Nie potwierdza zgodności z wymaganiami CKE.</p>
    {onValidate && <button type="button" className="button secondary" disabled={busy} onClick={() => void onValidate()}>
      {busy ? "Sprawdzanie…" : "Sprawdź matematykę ponownie"}</button>}
    {report && <p className={styles.note}>Walidator: {report.validator_version}. Raport powiązany z dokładną treścią szkicu.</p>}
  </section>;
}
