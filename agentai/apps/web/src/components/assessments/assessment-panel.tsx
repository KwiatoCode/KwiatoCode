"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import type { MaterialRead } from "@/lib/material-contract";
import { fetchMaterial } from "@/lib/material-client";
import { AssessmentForm } from "./assessment-form";
import { AssessmentHistory } from "./assessment-history";
import styles from "./assessments.module.css";
export function AssessmentPanel({ id }: { id: string }) {
  const [material, setMaterial] = useState<MaterialRead | null>(null), [error, setError] = useState("");
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    fetchMaterial(id, controller.signal).then((m) => { if (!controller.signal.aborted) setMaterial(m); })
      .catch((cause: unknown) => { if (!controller.signal.aborted) setError(cause instanceof Error ? cause.message : "Błąd odczytu."); });
    return () => controller.abort();
  }, [id]);
  return <section className={styles.stack}>
    <Link href={`/materialy/${id}`}>← Powrót do materiału i PDF</Link>
    <h1 className="page-title">Odpowiedzi i diagnoza cząstkowa</h1>
    <p className="page-intro">Ocena końcowych odpowiedzi do zatwierdzonego zestawu w stylu maturalnym, z katalogu matematyki lub starszych równań P0/P1. Wynik tego zestawu nie określa przygotowania do całej matury.</p>
    {error && <p role="alert" className={styles.error}>{error} Odśwież stronę, aby ponowić odczyt.</p>}
    {!material && !error && <p role="status">Odczyt zatwierdzonego materiału…</p>}
    {material && !error && <><h2>{material.title}</h2>
      {material.status === "READY" ? <AssessmentForm material={material} onSaved={() => setRevision((r) => r + 1)} /> :
        <p role="alert" className={styles.error}>Najpierw zatwierdź materiał. Szkicu nie można użyć do zapisu oceny.</p>}
      <AssessmentHistory id={id} revision={revision} />
    </>}
  </section>;
}
