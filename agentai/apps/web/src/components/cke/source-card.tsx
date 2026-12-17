"use client";
import { useState } from "react";
import { fetchSourceHistory } from "@/lib/cke-client";
import { kindLabels, type SourceHistory, type SourceRecord } from "@/lib/cke-contract";
import styles from "./sources.module.css";
export function SourceCard({ source, catalogHash }: { source: SourceRecord; catalogHash: string }) {
  const [history, setHistory] = useState<SourceHistory | null>(null);
  const [busy, setBusy] = useState(false), [error, setError] = useState("");
  async function loadHistory() {
    setBusy(true); setError(""); setHistory(null);
    try {
      const result = await fetchSourceHistory(source.id);
      if (result.catalog_sha256 !== catalogHash) throw new Error("Katalog zmienił się. Odśwież wyniki wyszukiwania.");
      setHistory(result);
    } catch { setError("Nie potwierdzono historii. Ponów odczyt lub odśwież wyniki wyszukiwania."); }
    finally { setBusy(false); }
  }
  return <article className={`panel ${styles.card}`}>
    <span className="badge">{kindLabels[source.kind]} · {source.year}</span>
    <h2>{source.title}</h2><p>{source.description}</p>
    {source.kind === "ZASADY" && <p className={styles.notice}>Dokument zawiera rozwiązania — dla korepetytora.</p>}
    <p>Formuła {source.formula} · poziom podstawowy · wersja w katalogu: {source.revision}</p>
    <div className={styles.tags}>{source.tags.slice(0,5).map(tag=><span key={tag}>{tag}</span>)}</div>
    <div className={styles.actions}>
      <a className="button primary" href={source.source_url} target="_blank" rel="noopener noreferrer" referrerPolicy="no-referrer">Otwórz PDF u źródła ↗</a>
      <a className="button secondary" href={source.landing_url} target="_blank" rel="noopener noreferrer" referrerPolicy="no-referrer">Strona publikacji ↗</a>
      <button className="button secondary" type="button" onClick={loadHistory} disabled={busy}>{busy ? "Odczyt historii…" : "Pokaż historię wersji"}</button>
    </div>
    {error && <p role="alert">{error}</p>}
    {history && <section aria-label={`Historia: ${source.title}`}>
      <p className={styles.muted}>Zarejestrowano pobranie: {source.retrieved_on}. Link źródłowy może obecnie prowadzić do nowszego pliku.</p><h3>Historia wersji — {history.versions.length}</h3>
      <p className={styles.muted}>Suma kontrolna identyfikuje pobrany plik. Nie potwierdza aktualności wymagań ani poprawności matematycznej.</p>
      {history.versions.map((v) => <details key={v.revision} className={styles.version}>
        <summary>Wersja {v.revision} · {v.retrieved_on}</summary>
        <p>{v.title}</p><p>{v.description}</p>
        <p>Rozmiar przy imporcie: {v.size_bytes.toLocaleString("pl-PL")} bajtów</p>
        <p>SHA-256: <code>{v.sha256}</code></p>
        <a href={v.source_url} target="_blank" rel="noopener noreferrer" referrerPolicy="no-referrer">Adres źródłowy tej wersji ↗</a>
      </details>)}
    </section>}
  </article>;
}
