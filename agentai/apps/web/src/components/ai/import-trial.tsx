"use client";
import { useState } from "react";
import Link from "next/link";
import type { CallView } from "@/lib/ai-live-contract";
import { canImport, importMaterial } from "@/lib/ai-material";

export function ImportTrial({ call }: { call: CallView }) {
  const [busy, setBusy] = useState(false), [saved, setSaved] = useState("");
  const [error, setError] = useState("");
  const eligible = canImport(call);
  async function save() {
    if (busy || !eligible) return;
    setBusy(true); setError("");
    try { setSaved((await importMaterial(call.request_id)).id); }
    catch (cause) { setError(cause instanceof Error ? cause.message : "Nie potwierdzono importu."); }
    finally { setBusy(false); }
  }
  return <section aria-label="Zapis równania z AI do materiałów" style={{ marginTop: "1rem" }}>
    <button className="button secondary" disabled={busy || !eligible} onClick={save}>
      {busy ? "Sprawdzanie i zapis…" : saved ? "Odczytaj ten sam zapis — bez AI" : "Zapisz szkic w Materiałach — bez AI"}
    </button>
    <p><small>{eligible ? "Zapis jednego równania. Kroki rozwiązania i punktacja powstaną lokalnie; następnie sprawdzi je walidator. Bez nowego wywołania i kosztu API."
      : "Import wymaga COMPLETE i poprawnej odpowiedzi VERIFIED. Błędnej próby nie poprawiamy automatycznie."}</small></p>
    {saved && <p role="status">Zapis potwierdzony. <Link href={`/materialy/${saved}`}>Otwórz materiał i decyzję korepetytora</Link>.</p>}
    {error && <p role="alert">{error}</p>}
    <small>Ponowienie importu, również po F5, otwiera ten sam zapis. Nie tworzy nowej próby AI. Zatwierdzenie jest osobnym krokiem.</small>
  </section>;
}
