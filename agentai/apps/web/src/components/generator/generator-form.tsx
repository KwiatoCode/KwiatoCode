"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import { examBounds, type GenerationParameters } from "@/lib/generator-contract";
import { isGeneratorCatalogue, isExamCatalogue, type GeneratorCatalogue, type ExamCatalogue } from "@/lib/generator-catalogue";
import { curriculumBounds } from "@/lib/worksheet-limits";
import { smallJson } from "@/lib/server/small-json";
import styles from "./generator.module.css";

type Props = { busy: boolean; onGenerate: (data: GenerationParameters) => Promise<void> };
export function GeneratorForm({ busy, onGenerate }: Props) {
  const [mode, setMode] = useState<"exam" | "curriculum">("exam");
  const [seed, setSeed] = useState("2027"), [area, setArea] = useState("all"), [query, setQuery] = useState("");
  const [duration, setDuration] = useState("45");
  const [selected, setSelected] = useState<string[]>([]), [count, setCount] = useState("10");
  const [catalogue, setCatalogue] = useState<GeneratorCatalogue | ExamCatalogue | null>(null), [error, setError] = useState(""), [reload, setReload] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    void (async () => {
      setError(""); setCatalogue(null); setSelected([]); setArea("all"); setQuery("");
      try {
        const response = await fetch(mode === "exam" ? "/api/generation/exam-catalogue" : "/api/generation/catalogue", { cache: "no-store", signal: controller.signal });
        if (!response.ok) throw Error("Nie udało się pobrać tematów. Sprawdź połączenie i ponów.");
        const result = await smallJson(response, 64000);
        if (!(mode === "exam" ? isExamCatalogue(result) : isGeneratorCatalogue(result))) throw Error("Katalog tematów ma nieprawidłowy format.");
        if (!controller.signal.aborted) { setCatalogue(result as GeneratorCatalogue | ExamCatalogue); setSelected((current) => current.filter((id) => (result as GeneratorCatalogue | ExamCatalogue).skills.some((skill) => skill.id === id))); }
      } catch (cause) { if (!controller.signal.aborted) setError(cause instanceof Error ? cause.message : "Błąd katalogu."); }
    })();
    return () => controller.abort();
  }, [reload, mode]);
  const bounds = mode === "exam" ? examBounds : curriculumBounds;
  const visible = catalogue?.skills.filter((skill) => (area === "all" || skill.area_id === area) &&
    skill.title.toLocaleLowerCase("pl").includes(query.trim().toLocaleLowerCase("pl"))) ?? [];
  const capacity = Math.min(30, catalogue?.skills.filter((skill) => selected.includes(skill.id)).reduce((sum, skill) => sum + skill.max_count, 0) ?? 0);
  function toggle(id: string) { setSelected((current) => current.includes(id) ? current.filter((item) => item !== id) : [...current, id]); }
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!catalogue || selected.length === 0 || Number(count) > capacity) return;
    const form = new FormData(event.currentTarget);
    await onGenerate({ topic: mode === "exam" ? "EXAM_MATHEMATICS" : "BASIC_MATHEMATICS", kind: "WORKSHEET",
      difficulty: form.get("difficulty") === "P0" ? "P0" : "P1", count: Number(count),
      duration_minutes: Number(form.get("duration")), seed: Number(seed),
      skill_ids: catalogue.skills.filter((skill) => selected.includes(skill.id)).map((skill) => skill.id) });
  }
  return <form className={`panel ${styles.form}`} onSubmit={submit} aria-busy={busy}>
    <div className={styles.formHeading}><div><p className="eyebrow">KREATOR ZESTAWU</p><h2>Co dziś ćwiczymy?</h2></div><span className="badge">{catalogue ? `${catalogue.areas.length} działów · ${catalogue.skills.length} tematów` : "Wczytywanie zakresu"}</span></div>
    <div className={styles.modeRow}>
    <label className={styles.field}>Tryb generatora<select aria-label="Tryb generatora" value={mode} disabled={busy} onChange={(event) => setMode(event.target.value as "exam" | "curriculum")}>
      <option value="exam">Zadania maturalne — styl CKE</option><option value="curriculum">Ćwiczenia tematyczne</option>
    </select></label>
    <p className={styles.muted}>{mode === "exam" ? "Autorskie zadania ABCD, prawda/fałsz i otwarte. Inspirowane formami maturalnymi; nie są oficjalnymi zadaniami ani pełnym arkuszem CKE." : "Jeden temat lub mieszana karta pracy z działów matematyki na poziomie podstawowym."}</p>
    </div>
    {catalogue && <div className={styles.presets} aria-label="Szybkie ustawienia zestawu"><span>Zacznij od:</span><button type="button" disabled={busy} onClick={() => {setSelected(catalogue.skills.slice(0,5).map(s=>s.id));setCount("5");setDuration("20");}}>Szybka powtórka <small>5 zadań · 20 min</small></button><button type="button" disabled={busy} onClick={() => {setSelected(catalogue.skills.map(s=>s.id));setCount("30");setDuration("120");}}>Przekrój działów <small>30 zadań · 120 min</small></button><button type="button" disabled={busy || !visible.length} onClick={() => {setSelected(visible.map(s=>s.id));setCount(String(Math.min(10,visible.reduce((sum,s)=>sum+s.max_count,0))));setDuration("45");}}>Wybrane tematy <small>do 10 zadań · 45 min</small></button></div>}
    {error && <p role="alert" className={styles.error}>{error} <button type="button" className="button secondary" onClick={() => setReload((n) => n + 1)}>Ponów pobieranie</button></p>}
    {!catalogue && !error && <p role="status">Pobieranie katalogu tematów…</p>}
    <fieldset disabled={busy || !catalogue} className={styles.fieldset}>
      <legend className={styles.srOnly}>Parametry karty pracy</legend>
      <div className={styles.topicPanel}><h3 className={styles.panelHeading}><span>01</span> Zakres tematyczny</h3><div className={styles.searchRow}>
      <label className={styles.field}>Dział<select aria-label="Dział" value={area} onChange={(event) => setArea(event.target.value)}>
        <option value="all">Wszystkie działy</option>
        {catalogue?.areas.map((item) => <option value={item.id} key={item.id}>{item.title}</option>)}
      </select></label>
      <label className={styles.field}>Szukaj tematu<input aria-label="Szukaj tematu" type="search" value={query} placeholder="Np. procenty, funkcja, trójkąt" onChange={(event) => setQuery(event.target.value)} /></label>
      </div><div className={styles.selectionActions}>
        <button type="button" className="button secondary" disabled={!visible.length} onClick={() => setSelected((current) => [...new Set([...current, ...visible.map((skill) => skill.id)])])}>Zaznacz widoczne</button>
        <button type="button" className="button secondary" disabled={!selected.length} onClick={() => setSelected([])}>Wyczyść wybór</button>
      </div>
      <div className={styles.topics} role="group" aria-label="Tematy zadań">
        {visible.map((skill) => <label key={skill.id} className={styles.topic}><input type="checkbox" aria-label={skill.title} checked={selected.includes(skill.id)} onChange={() => toggle(skill.id)} /><span>{skill.title}{"format" in skill && <small className={styles.variantLimit}>{skill.format === "CHOICE" ? "Wybór ABCD" : skill.format === "TRUE_FALSE" ? "Prawda / fałsz" : "Zadanie otwarte"}</small>}{skill.max_count < 30 && <small className={styles.variantLimit}> do {skill.max_count} różnych wariantów w karcie</small>}</span></label>)}
        {catalogue && !visible.length && <p>Brak tematów pasujących do wyszukiwania.</p>}
      </div>
      <p className={styles.hint} role="status">Wybrano: {selected.length} z {catalogue?.skills.length ?? 0} tematów. Wybór pozostaje po zmianie działu.</p>
      {selected.length > Number(count) && <p className={styles.notice}>Wybrano więcej tematów niż zadań. Ten zestaw obejmie {count} tematów; kolejny numer zestawu może wybrać inne. Aby ująć więcej tematów, zwiększ liczbę zadań lub utwórz kilka kart.</p>}
      {capacity > 0 && Number(count) > capacity && <p className={styles.notice}>Wybrane tematy pozwalają na maksymalnie {capacity} różnych zadań w jednej karcie. Zmniejsz liczbę zadań lub zaznacz więcej tematów.</p>}
      </div><div className={styles.parametersPanel}><h3 className={styles.panelHeading}><span>02</span> Ustawienia zestawu</h3>
      <label className={styles.field}>Poziom ćwiczeń<select aria-label="Poziom ćwiczeń" name="difficulty" defaultValue="P1">
        <option value="P0">P0 — wprowadzenie</option><option value="P1">P1 — standardowe ćwiczenie</option>
      </select></label>
      <div className={styles.row}>
        <label className={styles.field}>Liczba zadań<input aria-label="Liczba zadań" name="count" type="number" required step="1" value={count} onChange={(event) => setCount(event.target.value)}
          min={bounds.count.minimum} max={capacity || bounds.count.maximum} /></label>
        <label className={styles.field}>Planowany czas (min)<input aria-label="Planowany czas (min)" name="duration" type="number" required step="1" value={duration} onChange={event=>setDuration(event.target.value)}
          min={bounds.duration_minutes.minimum} max={bounds.duration_minutes.maximum} /></label>
      </div>
      <label className={styles.field}>Numer zestawu (seed)<input aria-label="Numer zestawu (seed)" name="seed" type="number" required step="1" value={seed}
        min={bounds.seed.minimum} max={bounds.seed.maximum} onChange={(event) => setSeed(event.target.value)} /></label>
      <p className={styles.hint}>Te same tematy, parametry i wersja generatora odtworzą zestaw. Zadania powstają lokalnie, bez płatnego wywołania AI.</p>
      <button type="button" className={`button secondary ${styles.seedButton}`} onClick={() => setSeed(String(crypto.getRandomValues(new Uint32Array(1))[0] % 1000000000))}>Zmień numer zestawu</button>
      <div className={styles.readySummary}><strong>{count || "0"} zadań</strong><span>{duration || "0"} minut · {selected.length} tematów</span></div>
      <button type="submit" className={`button primary ${styles.submit}`} disabled={selected.length === 0 || Number(count) > capacity}>{busy ? "Tworzenie zestawu…" : "Generuj zestaw"}</button>
      <p className={styles.hint}>Oficjalnych arkuszy szukasz w <Link href="/zrodla-cke">Źródłach CKE ↗</Link>. Tutaj tworzysz własny materiał.</p></div>
    </fieldset>
    {catalogue && <details className={styles.scope}><summary>Zakres i wersja katalogu</summary>
      <p>{catalogue.areas.length} działów · {catalogue.skills.length} tematów · {catalogue.version}</p>
      <ul>{catalogue.limitations.map((item, i) => <li key={i}>{item}</li>)}</ul>
    </details>}
  </form>;
}
