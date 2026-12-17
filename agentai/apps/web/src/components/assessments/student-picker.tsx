"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import type { StudentPage } from "@/lib/students-contract";
import { fetchStudents } from "@/lib/students-client";
import styles from "./assessments.module.css";

export function StudentPicker({ value, disabled, onChange }: { value: string; disabled: boolean; onChange: (id: string) => void }) {
  const [offset, setOffset] = useState(0), [revision, setRevision] = useState(0);
  const [data, setData] = useState<StudentPage | null>(null), [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    fetchStudents(offset, controller.signal).then((r) => { if (!controller.signal.aborted) { setData(r); setError(""); } })
      .catch(() => { if (!controller.signal.aborted) setError("Nie odczytano uczniów. Ponów odczyt."); });
    return () => controller.abort();
  }, [offset, revision]);
  const page = (next: number) => { onChange(""); setData(null); setError(""); setOffset(next); };
  return <section>
    <label className={styles.field}>Profil testowy ucznia
      <select className={styles.select} value={value} disabled={disabled || !data || !!error} onChange={(e) => onChange(e.target.value)} required>
        <option value="">Wybierz ucznia z tej strony listy</option>
        {data?.items.map((s) => <option key={s.id} value={s.id}>{s.pseudonym}</option>)}
      </select>
    </label>
    {error && <p role="alert" className={styles.error}>{error}</p>}
    {!data && !error && <p role="status">Odczyt profili…</p>}
    {data?.total === 0 && <p>Najpierw <Link href="/uczniowie">dodaj profil testowy w Uczniach</Link>.</p>}
    <div className={styles.toolbar}>
      <button type="button" className="button secondary" disabled={disabled || !data || offset === 0} onClick={() => page(Math.max(0, offset - 20))}>Poprzedni uczniowie</button>
      <button type="button" className="button secondary" disabled={disabled || !data || offset + 20 >= data.total} onClick={() => page(offset + 20)}>Następni uczniowie</button>
      <button type="button" className="button secondary" disabled={disabled} onClick={() => { setError(""); setRevision((n) => n + 1); }}>Odśwież uczniów</button>
    </div>
  </section>;
}
