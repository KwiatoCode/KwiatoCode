import Link from "next/link";
import type { StudentPage } from "@/lib/students-contract";
import styles from "./students.module.css";

type Props = { data: StudentPage | null; loading: boolean; error: string; refresh: (offset?: number) => void };
export function StudentList({ data, loading, error, refresh }: Props) {
  return <section className={`panel ${styles.listCard}`} aria-labelledby="students-title" aria-busy={loading}>
    <div className={styles.listHeader}><div><p className="eyebrow">TWOJA LISTA</p>
      <h2 id="students-title">Uczniowie {data && <span className={styles.count}>{data.total}</span>}</h2></div>
      <button type="button" className="button secondary" disabled={loading} onClick={() => refresh()}>Odśwież</button>
    </div>
    {loading && <p role="status" className={styles.muted}>Pobieranie profili z bazy…</p>}
    {error && <p role="alert" className={styles.error}>{error} Użyj przycisku „Odśwież”.</p>}
    {!loading && !error && data?.total === 0 && <div className={styles.empty}>
      <h3>Tu pojawi się Twój pierwszy uczeń</h3><p>Wypełnij formularz obok. Zapisane profile pozostaną po odświeżeniu strony.</p>
    </div>}
    {!loading && !error && data && data.total > 0 && data.items.length === 0 &&
      <p className={styles.muted}>Na tej stronie nie ma profili. Wróć do poprzedniej strony.</p>}
    {data && !error && <ul className={styles.cards}>
      {data.items.map((student) => <li key={student.id} className={styles.card}>
        <span className="badge">MATURA {student.exam_year}</span><h3>{student.pseudonym}</h3>
        <dl className={styles.facts}>
          <div><dt>Cel</dt><dd>{student.target_percent}%</dd></div>
          <div><dt>Lekcje / tydzień</dt><dd>{student.lessons_per_week}</dd></div>
          <div><dt>Nauka / tydzień</dt><dd>{student.study_minutes_per_week} min</dd></div>
        </dl>
        <Link className="button secondary" href={`/uczniowie/${student.id}/postepy`}>Historia i wyniki</Link>
      </li>)}
    </ul>}
    {data && data.total > 0 && <nav className={styles.pagination} aria-label="Strony listy uczniów">
      <button type="button" className="button secondary" disabled={loading || data.offset === 0}
        onClick={() => refresh(Math.max(0, data.offset - data.limit))}>Poprzednia</button>
      <span>Strona {Math.floor(data.offset / data.limit) + 1} z {Math.max(1, Math.ceil(data.total / data.limit))}</span>
      <button type="button" className="button secondary" disabled={loading || data.offset + data.limit >= data.total}
        onClick={() => refresh(data.offset + data.limit)}>Następna</button>
    </nav>}
  </section>;
}
