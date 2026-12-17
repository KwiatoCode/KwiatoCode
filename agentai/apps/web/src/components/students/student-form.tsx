"use client";
import { useRef, useState, type FormEvent } from "react";
import type { StudentCreate } from "@/lib/students-contract";
import { saveStudent } from "@/lib/students-client";
import { StudentFields } from "./student-fields";
import styles from "./students.module.css";

export function StudentForm({ onSaved }: { onSaved: () => void }) {
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const busy = useRef(false);
  const retry = useRef({ fingerprint: "", id: "" });
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy.current) return;
    const form = event.currentTarget;
    const values = new FormData(form);
    const fields = {
      pseudonym: String(values.get("pseudonym") ?? "").normalize("NFC").trim(),
      exam_year: Number(values.get("exam_year")), target_percent: Number(values.get("target_percent")),
      lessons_per_week: Number(values.get("lessons_per_week")),
      study_minutes_per_week: Number(values.get("study_minutes_per_week")),
    };
    if (!fields.pseudonym) { setError("Wpisz pseudonim ucznia."); return; }
    const fingerprint = JSON.stringify(fields);
    if (retry.current.fingerprint !== fingerprint) retry.current = { fingerprint, id: crypto.randomUUID() };
    const input: StudentCreate = { ...fields, request_id: retry.current.id };
    busy.current = true; setPending(true); setError(""); setMessage("");
    try {
      await saveStudent(input);
      retry.current = { fingerprint: "", id: "" };
      form.reset(); setMessage("Profil zapisany w bazie."); onSaved();
    } catch (cause: unknown) {
      setError(cause instanceof Error ? cause.message : "Brak potwierdzenia. Sprawdź listę przed kolejnym zapisem.");
    } finally { busy.current = false; setPending(false); }
  }
  return <section className={`panel ${styles.formCard}`} aria-labelledby="add-student-title">
    <p className="eyebrow">NOWY PROFIL</p><h2 id="add-student-title">Dodaj ucznia</h2>
    <p className={styles.muted}>Zacznij od celu i czasu na naukę. Wszystkie pola są wymagane.</p>
    <form onSubmit={submit}>
      <fieldset disabled={pending} className={styles.fieldset}><legend className={styles.srOnly}>Dane profilu ucznia</legend>
        <StudentFields />
        <button type="submit" className="button primary">{pending ? "Zapisywanie…" : "Zapisz ucznia"}</button>
      </fieldset>
      {error && <p className={styles.error} role="alert">{error}</p>}
      <p className={styles.success} role="status">{message}</p>
    </form>
  </section>;
}
