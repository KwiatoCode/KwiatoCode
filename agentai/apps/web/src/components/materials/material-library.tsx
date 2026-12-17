"use client";
import Link from "next/link";
import { useMaterials } from "./use-materials";
import styles from "./materials.module.css";
export const labels = { VERIFIED: "Sprawdzony matematycznie", REQUIRES_REVIEW: "Wymaga sprawdzenia", REJECTED: "Wykryto błąd" };
export function MaterialLibrary() {
  const { data, loading, error, refresh } = useMaterials();
  return <div className={styles.library}>
    <div className={styles.toolbar}><Link href="/generator" className="button primary">Nowy szkic</Link>
      <button type="button" className="button secondary" onClick={() => refresh()} disabled={loading}>Odśwież listę</button></div>
    <p role="status">{loading ? "Pobieranie materiałów…" : data ? `Zapisane materiały: ${data.total}` : ""}</p>
    {error && <p role="alert" className={styles.error}>{error}</p>}
    {data && data.total === 0 && <section className={`panel ${styles.box}`}><h2>Jeszcze nie ma materiałów</h2>
      <p>W generatorze wybierz „Zapisz szkic w Materiałach”. Samo generowanie nie zapisuje zestawu.</p></section>}
    {data && <ul className={styles.list}>{data.items.map((item) => <li className={`panel ${styles.box}`} key={item.id}>
      <span className="badge">{item.status === "READY" ? "GOTOWY · ZATWIERDZONY" : "SZKIC · NIEZATWIERDZONY"}</span>
      <h2><Link href={`/materialy/${item.id}`}>{item.title}</Link></h2>
      <p>{item.question_count} zadań · {labels[item.validation_status]}</p>
      <p className={styles.note}>Zapisano: {new Date(item.created_at).toLocaleString("pl-PL", { timeZone: "Europe/Warsaw" })}</p>
    </li>)}</ul>}
    {data && data.total > data.limit && <nav className={styles.toolbar} aria-label="Strony materiałów">
      <button className="button secondary" disabled={loading || data.offset === 0} onClick={() => refresh(Math.max(0, data.offset - data.limit))}>Poprzednia</button>
      <span>Strona {Math.floor(data.offset / data.limit) + 1}</span>
      <button className="button secondary" disabled={loading || data.offset + data.limit >= data.total || data.offset + data.limit > 1000000}
        onClick={() => refresh(data.offset + data.limit)}>Następna</button></nav>}
  </div>;
}
