"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import type { MaterialRead } from "@/lib/material-contract";
import { fetchMaterial } from "@/lib/material-client";
import { EditionActions } from "./edition-actions";
import { ApprovalPanel } from "./approval-panel";
import { MaterialEditor } from "./material-editor";
import { WorksheetPreview } from "../generator/worksheet-preview";
import styles from "./materials.module.css";

export function MaterialDetail({ id, editing = false }: { id: string; editing?: boolean }) {
  const [material, setMaterial] = useState<MaterialRead | null>(null), [error, setError] = useState("");
  const [loading, setLoading] = useState(true), [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    fetchMaterial(id, controller.signal).then((result) => {
      if (!controller.signal.aborted) setMaterial(result);
    }).catch((cause: unknown) => {
      if (!controller.signal.aborted) setError(cause instanceof Error ? cause.message : "Nie udało się wczytać materiału.");
    }).finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [id, revision]);
  const refresh = () => { setError(""); setLoading(true); setRevision((n) => n + 1); };
  const visible = material && material.id === id && !loading && !error;
  return <section className={styles.library}>
    <Link href="/materialy">← Wszystkie materiały</Link>
    <h1 className="page-title">{material?.title ?? "Zapisany szkic"}</h1>
    <p className="page-intro">Widok korepetytora z odpowiedziami. Nie jest przeznaczony do udostępnienia uczniowi.</p>
    <p role="status">{loading ? "Odczyt z bazy…" : material ? "Szkic i raport odczytane z bazy." : ""}</p>
    {error && <p role="alert" className={styles.error}>{error}</p>}
    {error && <button className="button secondary" onClick={refresh}>Ponów odczyt</button>}
    {visible && material && material.content.worksheet.provider !== "ai-import" && !editing && <Link className="button primary" href={`/materialy/${material.id}/edytuj`}>Edytuj kopię</Link>}
    {visible && material && material.content.worksheet.provider !== "ai-import" && !editing && <p className={styles.note}>Numery zestawów opisują punkt wyjścia. Edytowane kopie odtwarzaj z zapisu w bazie, nie wyłącznie z seeda.</p>}
    {visible && material && material.content.worksheet.provider !== "ai-import" && editing && <MaterialEditor key={material.id} material={material} />}
    {visible && material && material.content.worksheet.provider === "ai-import" && <p className={styles.note}>
      Import zachowuje równanie i odpowiedź z rejestru AI. Rozwiązanie przygotował lokalny kod.
      W tym etapie edycja importowanych materiałów jest zablokowana; szablonowe szkice nadal można edytować.
      {editing && <Link href={`/materialy/${material.id}`}> Otwórz podgląd i zatwierdzanie.</Link>}
    </p>}
    {visible && material && !editing && <ApprovalPanel key={`${material.id}-${revision}`} material={material} onApproved={setMaterial} onRefresh={refresh} />}
    {visible && material && !editing && <EditionActions id={material.id} approved={material.status === "READY"} />}
    {visible && material?.status === "READY" && !editing && <Link className="button primary" href={`/materialy/${material.id}/diagnoza`}>Zapisz odpowiedzi ucznia / historia</Link>}
    {visible && material && !editing && <WorksheetPreview worksheet={material.content.worksheet} report={material.content.report}
      validationBusy={false} validationError="" saved approved={material.status === "READY"} />}
  </section>;
}
