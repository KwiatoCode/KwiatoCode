"use client";
import { useRef, useState } from "react";
import type { MaterialRead } from "@/lib/material-contract";
import type { AssessmentCreate, StudentAnswer } from "@/lib/assessment-contract";
import { isAssessmentCreate } from "@/lib/assessment-input";
import { saveAssessment } from "@/lib/assessment-client";
import { approvalHash } from "@/lib/approval-validate";
import { AnswerRow } from "./answer-row";
import { StudentPicker } from "./student-picker";
import styles from "./assessments.module.css";
export function AssessmentForm({ material, onSaved }: { material: MaterialRead; onSaved: () => void }) {
  const [student, setStudent] = useState(""), [confirmed, setConfirmed] = useState(false);
  const [answers, setAnswers] = useState<StudentAnswer[]>(() => material.content.worksheet.questions.map((q) => ({ question_id: q.id, answer: "", assistance: "UNKNOWN", seconds: null, error_kind: "UNKNOWN" })));
  const [busy, setBusy] = useState(false), [saved, setSaved] = useState("");
  const [error, setError] = useState(""), [locked, setLocked] = useState(false);
  const pending = useRef<AssessmentCreate | null>(null), guard = useRef(false);
  async function save() {
    if (guard.current || saved) return;
    guard.current = true; setBusy(true); setError("");
    try {
      if (!pending.current) pending.current = { request_id: crypto.randomUUID(), material_id: material.id,
        student_id: student, expected_hash: await approvalHash(material), confirmed: true,
        answers: structuredClone(answers) };
      if (!isAssessmentCreate(pending.current)) { pending.current = null; throw new Error("Sprawdź odpowiedzi, czasy i profil ucznia."); }
      setLocked(true);
      const result = await saveAssessment(pending.current);
      setSaved(result.id); onSaved();
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Zapis niepotwierdzony."); }
    finally { setBusy(false); guard.current = false; }
  }
  return <form className={`panel ${styles.card} ${styles.stack}`} onSubmit={(e) => { e.preventDefault(); if (confirmed && student) void save(); }}>
    <p className="eyebrow">OCENA ZAPISANYCH ODPOWIEDZI</p><h2>Wpisz odpowiedzi ucznia</h2>
    <p className={styles.note}>Wynik zostanie przypisany do wybranego profilu ucznia. Odpowiedzi nie są wysyłane do modelu. Nie ma automatycznego zapisu; F5 przed zapisaniem usuwa formularz.</p>
    <StudentPicker value={student} disabled={busy || locked} onChange={setStudent} />
    <p className={styles.note}>Przepisz końcową odpowiedź ucznia zgodnie z poleceniem i wskazówką przy polu odpowiedzi. Nie zamieniaj dokładnych ułamków na przybliżenia. Nierozpoznany zapis zostanie oznaczony do sprawdzenia.</p>
    {material.content.worksheet.questions.map((q, i) => <AnswerRow key={q.id} number={q.number} statement={q.statement} answerType={q.answer_type}
      value={answers[i]} disabled={busy || locked} change={(value) => setAnswers((rows) => rows.map((row, j) => j === i ? value : row))} />)}
    <label className={styles.check}><input type="checkbox" checked={confirmed} disabled={busy || locked} onChange={(e) => setConfirmed(e.target.checked)} />
      Potwierdzam profil ucznia i zapis wpisanych odpowiedzi. Puste pola oznaczają brak odpowiedzi.
    </label>
    <button type="submit" className="button primary" disabled={busy || !confirmed || !student || !!saved}>
      {busy ? "Sprawdzanie i zapis…" : saved ? "Zapisano" : locked ? "Ponów ten sam zapis — bez AI" : "Sprawdź i zapisz wynik — bez AI"}
    </button>
    {error && <p role="alert" className={styles.error}>{error} Sprawdź historię poniżej. {locked ? "Pola zablokowane, aby ponowienie dotyczyło tej samej próby. Po F5 także najpierw sprawdź historię." : "Popraw wskazane pola i ponów zapis."}</p>}
    {saved && <p role="status" className={styles.ok}>Zapisano ocenę {saved}. Wynik znajdziesz w historii poniżej; pozostanie po F5.</p>}
    <p className={styles.note}>Nową próbę rozpocznij ponownym otwarciem tej strony po sprawdzeniu historii. Nie nadpisujemy wcześniejszych ocen; edycji zapisanej oceny jeszcze nie ma.</p>
  </form>;
}
