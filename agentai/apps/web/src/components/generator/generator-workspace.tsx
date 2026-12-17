"use client";

import { useRef, useState } from "react";
import type { GenerationParameters, Worksheet } from "@/lib/generator-contract";
import { requestPreview } from "@/lib/generator-client";
import { useValidation } from "./use-validation";
import { SaveMaterial } from "../materials/save-material";
import { GeneratorForm } from "./generator-form";
import { WorksheetPreview } from "./worksheet-preview";
import styles from "./generator.module.css";

export function GeneratorWorkspace() {
  const [worksheet, setWorksheet] = useState<Worksheet | null>(null);
  const [busy, setBusy] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const pending = useRef(false);
  const validation = useValidation();
  async function generate(parameters: GenerationParameters) {
    if (pending.current || validation.validating || saving) return;
    pending.current = true;
    validation.clearValidation();
    setBusy(true); setError(""); setWorksheet(null); setMessage("Tworzenie szkicu…");
    try {
      const result = await requestPreview(parameters);
      setWorksheet(result);
      setMessage(`Utworzono szkic: ${result.questions.length} zadań. Uruchamiam niezależne sprawdzenie.`);
      await validation.runValidation(result);
      requestAnimationFrame(() => { const preview = document.getElementById("worksheet-preview"); preview?.focus({preventScroll:true}); preview?.scrollIntoView({block:"start",behavior:window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth"}); });
      setMessage(`Szkic: ${result.questions.length} zadań. Wynik walidacji poniżej; materiał nie jest zatwierdzony.`);
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Nie udało się utworzyć szkicu.");
      setMessage("");
    } finally { pending.current = false; setBusy(false); }
  }
  return <>
    <div className={styles.workspace}>
      <GeneratorForm busy={busy || validation.validating || saving} onGenerate={generate} />
      <div className={styles.results}>
        <p role="status" className={styles.status}>{message}</p>
        {error && <p role="alert" className={styles.error}>{error}</p>}
        {worksheet ? <><SaveMaterial worksheet={worksheet} disabled={busy || validation.validating} onBusyChange={setSaving} /><WorksheetPreview worksheet={worksheet} report={validation.report} validationBusy={busy || validation.validating || saving}
          validationError={validation.validationError} onValidate={() => validation.runValidation(worksheet)} /></> :
          <section className={`panel ${styles.empty}`} aria-label="Miejsce na szkic">
            <span className={styles.symbol} aria-hidden="true">↳</span>
            <h2>{busy ? "Tworzenie zadań…" : "Tutaj pojawi się Twój zestaw"}</h2>
            <p>Wybierz szybkie ustawienie lub zaznacz własne tematy. Generator przygotuje zadania i sprawdzi ich matematykę.</p>
            <p>Zapisz zestaw w Materiałach, zatwierdź po przeglądzie i pobierz osobne HTML, PDF lub DOCX dla ucznia i nauczyciela.</p>
          </section>}
      </div>
    </div>
  </>;
}
