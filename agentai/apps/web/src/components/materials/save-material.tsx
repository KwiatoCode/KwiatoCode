"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import type { Worksheet } from "@/lib/generator-contract";
import type { MaterialCreate, MaterialRead } from "@/lib/material-contract";
import { saveMaterial } from "@/lib/material-client";
import styles from "./materials.module.css";

export function SaveMaterial({ worksheet, disabled, onBusyChange, copyMode = false, initialTitle, onTitleChange }: { worksheet: Worksheet; disabled: boolean; onBusyChange: (value: boolean) => void; copyMode?: boolean; initialTitle?: string; onTitleChange?: (title: string) => void }) {
  const [title, setTitle] = useState(initialTitle ?? worksheet.title);
  const [saved, setSaved] = useState<MaterialRead | null>(null);
  const [busy, setBusy] = useState(false), [error, setError] = useState("");
  const request = useRef<MaterialCreate | null>(null), pending = useRef(false), mounted = useRef(true);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending.current || disabled || saved) return;
    pending.current = true; setBusy(true); onBusyChange(true); setError("");
    try {
      const normalized = title.normalize("NFC").trim();
      if (!request.current || request.current.title !== normalized) {
        request.current = { request_id: crypto.randomUUID(), title: normalized, worksheet };
      }
      const result = await saveMaterial(request.current);
      if (mounted.current) setSaved(result);
    } catch (failure) {
      if (mounted.current) setError(failure instanceof Error ? failure.message : "Brak potwierdzenia zapisu.");
    } finally { pending.current = false; if (mounted.current) { setBusy(false); onBusyChange(false); } }
  }
  return <section className={`panel ${styles.box}`} aria-label="Zapis szkicu">
    <p className="eyebrow">04 / BIBLIOTEKA MATERIAŁÓW</p>
    <h2>{copyMode ? "Zapisz osobną kopię" : "Zachowaj ten szkic"}</h2>
    <p>Zapis obejmuje zadania i raport obliczony ponownie przez API. Nie zatwierdza materiału.</p>
    {copyMode && <p>Oryginał nie będzie nadpisany. Błędne zadania można zachować jako szkic, ale nie jako materiał gotowy.</p>}
    <form onSubmit={(event) => void submit(event)}>
      <label className={styles.field}>Tytuł materiału<input required maxLength={150} value={title}
        disabled={busy || saved !== null} onChange={(event) => { setTitle(event.target.value); onTitleChange?.(event.target.value); }} /></label>
      <button className="button primary" type="submit" disabled={busy || disabled || saved !== null}>
        {busy ? "Zapisywanie…" : saved ? "Szkic zapisany" : copyMode ? "Zapisz kopię w Materiałach" : "Zapisz szkic w Materiałach"}</button>
    </form>
    {error && <p role="alert" className={styles.error}>{error} Zmiana tytułu, treści lub ponowne generowanie oznacza nowy zapis.</p>}
    {saved && <p role="status" className={styles.success}>Zapisano w bazie. <Link href={`/materialy/${saved.id}`}>Otwórz zapisany szkic</Link></p>}
    <p className={styles.note}>Po błędzie ponów bez zmiany danych. Po odświeżeniu strony najpierw sprawdź bibliotekę.</p>
  </section>;
}
