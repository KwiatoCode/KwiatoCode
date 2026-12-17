"use client";
import { useEffect, useState } from "react";
import type { AssessmentPage } from "@/lib/assessment-contract";
import { fetchAssessments } from "@/lib/assessment-client";
import { AssessmentResult } from "./assessment-result";
import styles from "./assessments.module.css";
export function AssessmentHistory({ id, revision }: { id: string; revision: number }) {
  const [offset, setOffset] = useState(0), [refresh, setRefresh] = useState(0);
  const [data, setData] = useState<AssessmentPage | null>(null), [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    fetchAssessments(id, offset, controller.signal).then((r) => { if (!controller.signal.aborted) { setData(r); setError(""); } })
      .catch((e: unknown) => { if (!controller.signal.aborted) setError(e instanceof Error ? e.message : "Błąd historii."); });
    return () => controller.abort();
  }, [id, offset, revision, refresh]);
  const page = (next: number) => { setData(null); setError(""); setOffset(next); setRefresh((r) => r + 1); };
  return <section className={styles.stack} aria-label="Historia ocen tego materiału">
    <h2>Historia odpowiedzi dla tego materiału</h2>
    <button type="button" className="button secondary" onClick={() => page(0)}>Odśwież historię — bez AI</button>
    {error && <p role="alert" className={styles.error}>{error}</p>}
    {!data && !error && <p role="status">Odczyt historii…</p>}
    {data && !error && <><p className={styles.note}>Zapisane oceny: {data.total}. Kolejne próby nie nadpisują poprzednich.</p>
      {data.items.map((row) => <AssessmentResult key={row.id} value={row} />)}
      <div className={styles.toolbar}>
        <button type="button" className="button secondary" disabled={offset === 0} onClick={() => page(Math.max(0, offset - 10))}>Poprzednie oceny</button>
        <button type="button" className="button secondary" disabled={offset + 10 >= data.total} onClick={() => page(offset + 10)}>Następne oceny</button>
      </div></>}
  </section>;
}
