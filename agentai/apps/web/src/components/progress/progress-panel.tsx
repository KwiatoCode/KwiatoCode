"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import type { StudentProgress } from "@/lib/progress-contract";
import { fetchProgress } from "@/lib/progress-client";
import { ProgressSummary } from "./progress-summary";
import { ProgressHistory } from "./progress-history";
import styles from "./progress.module.css";

export function ProgressPanel({ id }: { id: string }) {
  const [data, setData] = useState<StudentProgress | null>(null);
  const [loading, setLoading] = useState(true), [error, setError] = useState("");
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController(); let active = true;
    const timer = setTimeout(() => controller.abort(), 20000);
    fetchProgress(id, controller.signal).then((value) => { if (active) setData(value); })
      .catch((e: unknown) => { if (active) setError(e instanceof Error ? e.message : "Nie potwierdzono odczytu wyników."); })
      .finally(() => { clearTimeout(timer); if (active) setLoading(false); });
    return () => { active = false; clearTimeout(timer); controller.abort(); };
  }, [id, revision]);
  function refresh() { setData(null); setError(""); setLoading(true); setRevision((n) => n + 1); }
  return <div className={styles.page}>
    <Link href="/uczniowie">← Uczniowie</Link>
    <Link className="button primary" href={`/uczniowie/${id}/plan`}>Plan powtórek — bez AI</Link>
    <header className={styles.heading}><div><p className="eyebrow">HISTORIA UCZNIA</p>
      <h1>Historia i wyniki{data ? ` — ${data.student.pseudonym}` : ""}</h1>
      <p>Odpowiedzi z zapisanych kart pracy. Odczyt bez AI i bez zmiany danych.</p></div>
      <button type="button" className="button secondary" disabled={loading} onClick={refresh}>Odśwież wyniki — bez AI</button>
    </header>
    {loading && <p role="status">Odczyt zapisanych ocen…</p>}
    {error && <p role="alert" className={styles.error}>{error} Brak odczytu nie oznacza braku ocen.</p>}
    {data && !loading && !error && <><ProgressSummary data={data} /><ProgressHistory key={revision} records={data.assessments} /></>}
    <p className={styles.note}>Widok korepetytora zawiera poprawne odpowiedzi. Nie udostępniaj panelu uczniowi. Dane w tym widoku należą do wybranego profilu ucznia.</p>
  </div>;
}
