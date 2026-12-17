"use client";
import { useEffect, useState, type FormEvent } from "react";
import { fetchSources } from "@/lib/cke-client";
import { kindLabels, type SourceFilters, type SourcePage } from "@/lib/cke-contract";
import { parseSourceFilters } from "@/lib/cke-validate";
import { SourceCard } from "./source-card";
import styles from "./sources.module.css";
const initial: SourceFilters = { q: "", kind: null, year: null, offset: 0 };
export function SourceLibrary() {
  const [q, setQ] = useState(""), [kind, setKind] = useState(""), [year, setYear] = useState("");
  const [filters, setFilters] = useState(initial), [reload, setReload] = useState(0);
  const [page, setPage] = useState<SourcePage | null>(null), [busy, setBusy] = useState(true), [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController(); let active = true;
    const timer = setTimeout(() => controller.abort(), 15000);
    fetchSources(filters, controller.signal).then((result) => { if (active) setPage(result); })
      .catch(() => { if (active) setError("Nie potwierdzono odczytu. Ponów próbę; to nie oznacza braku źródeł."); })
      .finally(() => { clearTimeout(timer); if (active) setBusy(false); });
    return () => { active = false; clearTimeout(timer); controller.abort(); };
  }, [filters, reload]);
  function load(next: SourceFilters) { setPage(null); setError(""); setBusy(true); setFilters(next); setReload((n) => n + 1); }
  function submit(event: FormEvent) {
    event.preventDefault();
    const p = new URLSearchParams({ q });
    if (kind) p.set("kind", kind);
    if (year) p.set("year", year);
    const parsed = parseSourceFilters(p);
    if (!parsed) { setPage(null); setError("Sprawdź tekst, rodzaj dokumentu i rok 2002–2100."); return; }
    load(parsed);
  }
  return <div className={styles.library}>
    <form className={`panel ${styles.filters}`} onSubmit={submit}>
      <label>Szukaj w tytułach, opisach i tagach<input value={q} maxLength={80} onChange={(e) => setQ(e.target.value)} placeholder="Np. maj 2025, formuła 2015, Warszawa" /></label>
      <label>Rodzaj dokumentu<select value={kind} onChange={(e) => setKind(e.target.value)}>
        <option value="">Wszystkie rodzaje</option>{Object.entries(kindLabels).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
      </select></label>
      <label>Rok dokumentu<input type="number" min={2002} max={2100} value={year} onChange={(e) => setYear(e.target.value)} placeholder="Wszystkie lata" /></label>
      <button type="submit" className="button primary" disabled={busy}>Szukaj źródeł</button>
      <button type="button" className="button secondary" disabled={busy} onClick={() => { setQ(""); setKind(""); setYear(""); load(initial); }}>Wyczyść filtry</button>
    </form>
    <div className={styles.quickFilters} aria-label="Szybkie filtry źródeł"><span>Przeglądaj:</span>{[["", "Wszystkie dokumenty"],["ARKUSZ", "Arkusze egzaminacyjne"],["ZASADY", "Zasady oceniania"],["INFORMATOR", "Informatory"]].map(([value,label])=><button type="button" key={value} aria-pressed={(filters.kind ?? "") === value} disabled={busy} onClick={()=>{setKind(value);const params=new URLSearchParams({q});if(value)params.set("kind",value);if(year)params.set("year",year);const next=parseSourceFilters(params);if(next)load(next);}}>{label}</button>)}</div>
    <p className={styles.muted}>Rok oznacza rocznik dokumentu lub sesję arkusza. Nie jest deklaracją obowiązywania w roku matury ucznia. Wyszukiwanie nie obejmuje treści PDF.</p>
    <p className={styles.resultCount} role="status">{busy ? "Odczyt katalogu CKE…" : page ? `Znaleziono dokumentów: ${page.total} · ${page.total ? page.offset + 1 : 0}–${Math.min(page.offset + page.items.length,page.total)} na tej stronie` : ""}</p>
    {error && <div role="alert"><p>{error}</p><button className="button secondary" type="button" onClick={() => load(filters)} disabled={busy}>Ponów odczyt katalogu</button></div>}
    {page && page.total === 0 && <p>Brak źródeł dla tych filtrów. Zmień wyszukiwanie lub wyczyść filtry.</p>}
    {page && <div className={styles.list}>{page.items.map((source) => <SourceCard key={page.catalog_sha256 + source.id} source={source} catalogHash={page.catalog_sha256} />)}</div>}
    {page && page.total > 10 && <nav className={styles.actions} aria-label="Strony źródeł">
      <button type="button" className="button secondary" disabled={busy || page.offset === 0} onClick={() => load({ ...filters, offset: Math.max(0, page.offset - 10) })}>Poprzednia</button>
      <span>Strona {Math.floor(page.offset / 10) + 1} z {Math.ceil(page.total / 10)}</span>
      <button type="button" className="button secondary" disabled={busy || page.offset + 10 >= page.total} onClick={() => load({ ...filters, offset: page.offset + 10 })}>Następna</button>
    </nav>}
  </div>;
}
