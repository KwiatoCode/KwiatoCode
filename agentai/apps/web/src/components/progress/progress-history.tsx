"use client";
import Link from "next/link";
import { useState } from "react";
import type { AssessmentRead } from "@/lib/assessment-contract";
import { AssessmentResult } from "@/components/assessments/assessment-result";
import styles from "./progress.module.css";
export function ProgressHistory({ records }: { records: AssessmentRead[] }) {
  const [page, setPage] = useState(0);
  const pages = Math.max(1, Math.ceil(records.length / 10));
  return <section aria-labelledby="history-title">
    <h2 id="history-title">Historia ocen — od najnowszej</h2>
    <p className={styles.note}>Strony pokazują tę samą pobraną historię. Nowe zapisy zobaczysz po „Odśwież wyniki”. Szczegóły zachowują dane z chwili zapisu oceny.</p>
    {records.slice(page * 10, (page + 1) * 10).map((row) => <div className={styles.history} key={row.id}>
      <AssessmentResult value={row} />
      <Link href={`/materialy/${row.material_id}/diagnoza`}>Otwórz materiał i formularz kolejnej próby →</Link>
    </div>)}
    {records.length > 10 && <nav className={styles.pagination} aria-label="Strony historii ocen">
      <button type="button" className="button secondary" disabled={page === 0} onClick={() => setPage((n) => n - 1)}>Poprzednia</button>
      <span role="status">Strona {page + 1} z {pages}</span>
      <button type="button" className="button secondary" disabled={page + 1 >= pages} onClick={() => setPage((n) => n + 1)}>Następna</button>
    </nav>}
  </section>;
}
