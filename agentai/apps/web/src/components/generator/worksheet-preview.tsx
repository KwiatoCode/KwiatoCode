import {MathText,TaskStatement} from "@/components/math/math-text";
import type { MathReport } from "@/lib/validation-contract";
import { ValidationSummary } from "./validation-summary";
import { QuestionValidation } from "./question-validation";
import type { Worksheet } from "@/lib/generator-contract";
import { QuestionDetails } from "./question-details";
import styles from "./generator.module.css";

type Props = { worksheet: Worksheet; report: MathReport | null; validationBusy: boolean; validationError: string; onValidate?: () => Promise<void>; saved?: boolean; approved?: boolean };
export function WorksheetPreview({ worksheet, report, validationBusy, validationError, onValidate, saved = false, approved = false }: Props) {
  const { parameters } = worksheet;
  return <section className={`panel ${styles.preview}`} aria-labelledby="worksheet-title" tabIndex={-1} id="worksheet-preview">
    <div className={styles.previewHeader}><p className="eyebrow">02 / PODGLĄD KOREPETYTORA</p><span className="badge">{worksheet.provider === "exam" ? "ZADANIA MATURALNE · AUTORSKIE" : worksheet.provider === "curriculum" ? "KATALOG MATEMATYKI · BEZ AI" : worksheet.provider !== "ai-import" ? "SZABLON RÓWNAŃ · BEZ AI" : "RÓWNANIE Z AI · ROZWIĄZANIE LOKALNE"}</span></div>
    <h2 id="worksheet-title">{worksheet.title}</h2>
    <p className={styles.muted}>{parameters.difficulty} · {worksheet.questions.length} zadań · {worksheet.total_points} pkt{worksheet.provider !== "ai-import" ? ` · zestaw ${parameters.seed}` : " · import zapisanej próby; bez seeda do odtworzenia"}</p>
    <p className={styles.muted}>Plan: {parameters.duration_minutes} min. Szacunek zadań: {worksheet.estimated_minutes} min.</p>
    {worksheet.estimated_minutes > parameters.duration_minutes &&
      <p className={styles.notice}>Szacowany czas zadań przekracza plan. Zmniejsz liczbę zadań lub zwiększ czas.</p>}
    <p className={styles.notice}>{approved ? <><strong>Zatwierdzony.</strong> Nadal jest to podgląd korepetytora z odpowiedziami, nie wersja uczniowska.</> :
      <><strong>Wymaga przeglądu.</strong> Poprawna walidacja nie zastępuje Twojej decyzji. To nie jest materiał zatwierdzony ani wersja uczniowska.</>}</p>
    <ValidationSummary report={report} busy={validationBusy} error={validationError} onValidate={onValidate} approved={approved} />
    <ol className={styles.questions}>
      {worksheet.questions.map((question) => <li key={question.id} className={styles.question}>
        <div className={styles.questionHeader}><h3>Zadanie {question.number}</h3><span>{question.points} pkt · ok. {question.estimated_minutes} min</span></div>
        <TaskStatement className={styles.equation} text={question.statement}/>
        <details><summary>Odpowiedź i rozwiązanie dla korepetytora</summary>
          <p className={styles.answer}><MathText text={question.answer}/></p>
          <ol>{question.solution_steps.map((step, index) => <li key={index}><MathText text={step}/></li>)}</ol>
          <p className={styles.hint}>Proponowana punktacja (nie schemat CKE):</p>
          <ul>{question.scoring_rubric.map((item, index) => <li key={index}><MathText text={item.criterion}/> — {item.points} pkt</li>)}</ul>
        </details>
        <QuestionValidation result={report?.results[question.number - 1]} />
        <QuestionDetails question={question} />
      </li>)}
    </ol>
    <p className={styles.hint}>Szablon: {worksheet.template_version} · schemat podglądu: {worksheet.schema_version}.
      Punkty i czas są propozycją tego szablonu, nie punktacją CKE.</p>
    <p className={styles.hint}>{saved ? "Ten materiał i raport odczytano z bazy. Decyzja korepetytora jest pokazana osobno powyżej." : "Szkic nie jest zapisany automatycznie. Użyj przycisku zapisu; potwierdzenie pojawi się powyżej."}</p>
  </section>;
}
