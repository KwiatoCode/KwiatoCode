"use client";
import { useState } from "react";
import { useLiveAI } from "./use-live-ai";
import { LiveHistory } from "./live-history";
import { money } from "@/lib/ai-live-presentation";
import { LiveConnection } from "./live-connection";
export function LivePanel() {
  const { status, pending, busy, error, refresh, send, newTrial } = useLiveAI();
  const [confirmed, setConfirmed] = useState(false); const [difficulty, setDifficulty] = useState<"P0" | "P1">("P1");
  return <section className="panel settings-note" aria-label="Płatna próba AI" aria-busy={busy}>
    <p className="eyebrow">ETAP 12D / PRÓBY AI I MATERIAŁY</p>
    <h2>Próba połączenia i kontrola kosztów</h2>
    <p>Nowe próby używają polecenia linear-trial-v2. Stare ID odczytują dotychczasowy wynik, bez nowej wysyłki.</p>
    <p>Próba jest płatna po aktywacji. Nie wysyła profili uczniów, plików ani zapisanych materiałów.
      Dotychczasowy generator i PDF pozostają niezależne.</p>
    {error && <p role="alert">{error}</p>}
    {!status && !error && <p role="status">Odczytuję konfigurację…</p>}
    {status && <><LiveConnection status={status} />
      <p>Rezerwacja nowej próby: <strong>{money(status.reservation_grosz)}</strong>.
        Limit operacji: {money(status.settings.operation_limit_grosz)}.</p>
      <label>Poziom próby <select value={pending?.difficulty ?? difficulty} disabled={busy || !!pending}
        onChange={(e) => setDifficulty(e.target.value === "P0" ? "P0" : "P1")}><option value="P0">P0</option><option value="P1">P1</option></select></label>
      <p><label><input type="checkbox" checked={confirmed} disabled={busy} onChange={(e) => setConfirmed(e.target.checked)} />
        Świadomie uruchamiam płatną próbę. Koszt jest oszacowaniem, nie gwarancją kwoty faktury.</label></p>
      <button className="button primary" type="button" disabled={busy || !confirmed || (!status.ready_for_trial && !pending)}
        onClick={() => { void send(difficulty); }}>{busy ? "Trwa próba…" : pending ? "Sprawdź / ponów tę samą próbę" : "Wygeneruj próbne równanie — płatne"}</button>
      {pending && <><p>ID zachowane również po F5: {pending.request_id}</p>
        <button className="button secondary" type="button" disabled={busy} onClick={() => {
          if (window.confirm("Nowe ID może spowodować nowy koszt. Sprawdź wcześniej rejestr poprzedniej próby. Kontynuować?")) { newTrial(); setConfirmed(false); }
        }}>Nowa próba — nowe ID i możliwy nowy koszt</button></>}
      <LiveHistory status={status} /></>}
    <p><button className="button secondary" type="button" disabled={busy} onClick={() => { void refresh(); }}>Odśwież konfigurację i rejestr — bezpłatnie</button></p>
    <small>Aktywacja lokalna: dev.ps1 ai-setup. Wyłączenie: dev.ps1 ai-disable.
      Klucza nigdy nie wpisuj w tym panelu ani w czacie. Próba sama nie tworzy karty pracy. Poprawną odpowiedź zapisz osobnym przyciskiem w rejestrze; PDF wymaga zatwierdzenia.</small>
  </section>;
}
