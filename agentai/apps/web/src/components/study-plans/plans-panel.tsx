"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import type { StudentRead } from "@/lib/students-contract";
import type { PlanPage, PlanRead } from "@/lib/study-plan-contract";
import { fetchProgress } from "@/lib/progress-client";
import { fetchPlans } from "@/lib/study-plan-client";
import { PlanForm } from "./plan-form";
import { PlanCard } from "./plan-card";
import styles from "./plans.module.css";
export function PlansPanel({ id }: { id: string }) {
  const [student, setStudent] = useState<StudentRead | null>(null), [page, setPage] = useState<PlanPage | null>(null);
  const [offset, setOffset] = useState(0), [revision, setRevision] = useState(0), [busy, setBusy] = useState(true), [error, setError] = useState("");
  const [lastSaved, setLastSaved] = useState<PlanRead | null>(null);
  useEffect(() => {
    const controller = new AbortController(); let active = true;
    const timer = setTimeout(() => controller.abort(), 25000);
    Promise.all([fetchProgress(id, controller.signal), fetchPlans(id, offset, controller.signal)])
      .then(([progress, plans]) => { if (active) { setStudent(progress.student); setPage(plans); } })
      .catch(() => { if (active) setError("Nie potwierdzono odczytu profilu lub planów. To nie znaczy, że historia jest pusta."); })
      .finally(() => { clearTimeout(timer); if (active) setBusy(false); });
    return () => { active = false; clearTimeout(timer); controller.abort(); };
  }, [id, offset, revision]);
  function reload(next = offset) { setBusy(true); setError(""); setPage(null); setOffset(next); setRevision((n) => n + 1); }
  function saved(plan: PlanRead) { setLastSaved(plan); reload(0); }
  return <div className={styles.page}>
    <Link href={`/uczniowie/${id}/postepy`}>← Historia i wyniki ucznia</Link>
    <header><p className="eyebrow">ETAP 14B · PLAN I REALIZACJA SESJI</p><h1>Plan nauki — równania P0/P1</h1>
      <p>Wybierz daty i czas. Plan dotyczy równań P0/P1 i wykorzystuje do 50 najnowszych ocen tych równań. Pozostałe tematy są widoczne w historii wyników. Program nie kontaktuje się z modelem.</p></header>
    {student && <PlanForm student={student} onSaved={saved} />}
    {lastSaved && <section><h2>Ostatni potwierdzony zapis</h2><PlanCard plan={lastSaved} /></section>}
    <section><div className={styles.heading}><h2>Zapisane plany</h2><button type="button" className="button secondary" disabled={busy} onClick={() => reload()}>Odśwież historię — bez AI</button></div>
      {busy && <p role="status">Odczyt planów…</p>}{error && <p role="alert">{error}</p>}
      {page && !busy && !error && <><p>Planów: {page.total}. Każdy zapis zachowuje własne dane źródłowe i terminy.</p>
        {page.total === 0 && <p>Brak zapisanych planów. Nie oznacza to braku umiejętności.</p>}
        {page.items.map((p) => <PlanCard key={p.id} plan={p} />)}
        <div className={styles.heading}><button type="button" className="button secondary" disabled={offset === 0} onClick={() => reload(Math.max(0, offset - 10))}>Poprzednie</button>
          <span>Strona {Math.floor(offset/10)+1}</span><button type="button" className="button secondary" disabled={offset+10 >= page.total} onClick={() => reload(offset+10)}>Następne</button></div></>}
    </section><p className={styles.note}>Plan nie rezerwuje terminów i nie wysyła przypomnień. Statusy sesji oznaczasz ręcznie. Program sesji ucznia ustawiasz osobno w panelu programu nauki.</p>
  </div>;
}
