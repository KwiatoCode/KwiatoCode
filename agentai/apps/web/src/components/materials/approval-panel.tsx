"use client";
import { useEffect, useRef, useState } from "react";
import type { MaterialRead } from "@/lib/material-contract";
import { approveMaterial } from "@/lib/approval-client";
import styles from "./materials.module.css";
import approvalStyles from "./approval.module.css";

type Props = { material: MaterialRead; onApproved: (value: MaterialRead) => void; onRefresh: () => void };
export function ApprovalPanel({ material, onApproved, onRefresh }: Props) {
  const [confirmed, setConfirmed] = useState(false), [busy, setBusy] = useState(false), [error, setError] = useState("");
  const pending = useRef(false), mounted = useRef(true);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);
  const receipt = material.content.approval;
  const ready = material.status === "READY" && receipt !== null;
  const canApprove = material.validation_status === "VERIFIED";
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending.current || ready || !canApprove || !confirmed) return;
    pending.current = true; setBusy(true); setError("");
    try {
      const result = await approveMaterial(material, confirmed);
      if (mounted.current) onApproved(result);
    } catch (cause) {
      if (mounted.current) setError(cause instanceof Error ? cause.message : "Brak potwierdzenia decyzji.");
    } finally { pending.current = false; if (mounted.current) setBusy(false); }
  }
  return <section className={`panel ${styles.box}`} aria-label="Decyzja korepetytora" aria-busy={busy}>
    <p className="eyebrow">06 / DECYZJA KOREPETYTORA</p>
    <h2>{ready ? "Materiał zatwierdzony" : "Zatwierdź zapisany materiał"}</h2>
    {ready ? <div className={styles.success} role="status">
      <strong>READY · Zatwierdzony przez lokalnego korepetytora</strong>
      <p>{new Date(receipt.approved_at).toLocaleString("pl-PL", { timeZone: "Europe/Warsaw" })}</p>
      <p>Decyzja dotyczy tej dokładnej treści. „Edytuj kopię” utworzy osobny, niezatwierdzony szkic.</p>
    </div> : <>
      <p>Zanim zatwierdzisz, przejrzyj wszystkie zadania, odpowiedzi, kroki i punktację poniżej.</p>
      {!canApprove && <p className={styles.error}>Nie można zatwierdzić: są błędy lub zadania wymagające przeglądu. Popraw i zapisz kopię.</p>}
      <form onSubmit={(event) => void submit(event)}>
        <label className={approvalStyles.confirm}><input type="checkbox" checked={confirmed} required disabled={busy || !canApprove}
          onChange={(event) => setConfirmed(event.target.checked)} />
          <span>Przejrzałem zadania, odpowiedzi i punktację. Zatwierdzam ten materiał.</span></label>
        <button className="button primary" disabled={busy || !canApprove || !confirmed} type="submit">
          {busy ? "Ponowna walidacja i zapis decyzji…" : "Zatwierdź materiał"}</button>
      </form>
    </>}
    {error && <p role="alert" className={styles.error}>{error}</p>}
    <button className="button secondary" disabled={busy} type="button" onClick={onRefresh}>Odśwież status z bazy</button>
    <p className={styles.note}>Tylko lokalna decyzja, bez wysyłki, PDF i potwierdzenia zgodności z CKE. To nie jest wersja uczniowska.</p>
  </section>;
}
