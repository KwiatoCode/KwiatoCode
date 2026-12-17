import type { LiveStatus } from "@/lib/ai-live-contract";
import { lastResponse, trialDate } from "@/lib/ai-live-presentation";

export function LiveConnection({ status }: { status: LiveStatus }) {
  const received = lastResponse(status);
  return <div className="settings-note" aria-label="Konfiguracja i historia połączenia">
    <p><strong>{status.ready_for_trial ? "Konfiguracja gotowa do nowej próby" : status.reason}</strong></p>
    <p>Model: {status.settings.model ?? "nie wybrano"} · Klucz lokalny: {status.key_present ? "plik dostępny" : "brak pliku"}.</p>
    {received ? <><p><strong>W historii jest odebrana odpowiedź dla tego modelu.</strong></p>
      <p>Próba rozpoczęta: {trialDate(received.created_at)}. ID: {received.request_id}.</p>
      <p>To potwierdzenie historycznej próby, nie bieżący test klucza. Klucz mógł się od tego czasu zmienić.
        Poprawność matematyczną pokazujemy osobno przy zadaniu.</p></>
      : <p>W ostatnich 10 wpisach nie ma zakończonej odpowiedzi dla ustawionego modelu.
        Sam odczyt konfiguracji nie sprawdza połączenia ani autoryzacji.</p>}
  </div>;
}
