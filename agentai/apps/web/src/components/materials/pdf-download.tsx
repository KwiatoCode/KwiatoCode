"use client";
import { useState } from "react";

export function PdfDownload({ id, audience }: { id: string; audience: "uczen" | "nauczyciel" }) {
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const label = audience === "uczen" ? "ucznia" : "nauczyciela";
  async function download() {
    setBusy(true); setMessage("");
    try {
      const response = await fetch(`/materialy/${id}/${audience}/pdf?download=1`, {
        cache: "no-store", signal: AbortSignal.timeout(60000),
      });
      if (!response.ok || response.headers.get("content-type") !== "application/pdf") {
        await response.body?.cancel();
        const errors: Record<number, string> = { 409: "Najpierw zatwierdź materiał.",
          429: "Trwa inny eksport. Ponów po jego zakończeniu.", 404: "Nie znaleziono materiału." };
        throw new Error(errors[response.status] ?? "Nie udało się utworzyć PDF. Ponów próbę; materiał pozostaje w bazie.");
      }
      const blob = await response.blob();
      if (blob.size < 1000 || blob.size > 6000000 || (await blob.slice(0, 5).text()) !== "%PDF-") {
        throw new Error("Odpowiedź nie jest prawidłowym PDF. Nie rozpoczęto pobierania.");
      }
      const url = URL.createObjectURL(blob), link = document.createElement("a");
      link.href = url; link.download = `agentai-${id}-${audience}.pdf`;
      document.body.appendChild(link); link.click(); link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 30000);
      setMessage("PDF gotowy. Przekazano pobieranie przeglądarce.");
    } catch (error) {
      setMessage(error instanceof Error && error.name !== "TimeoutError" ? error.message :
        "Przekroczono czas eksportu. Ponów próbę; materiał pozostaje w bazie.");
    } finally { setBusy(false); }
  }
  return <div style={{ marginTop: 16 }}>
    <button className="button" type="button" disabled={busy} onClick={download}>
      {busy ? "Tworzenie PDF…" : `Pobierz PDF ${label}`}
    </button>
    <p role="status" aria-live="polite" style={{ fontSize: 13 }}>{message}</p>
  </div>;
}
