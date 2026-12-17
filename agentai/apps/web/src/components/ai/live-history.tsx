import { ImportTrial } from "./import-trial";
import type { CallView, LiveStatus } from "@/lib/ai-live-contract";
import { costNote, mathLabel, money, stateLabel, trialDate } from "@/lib/ai-live-presentation";

export function LiveResult({ call }: { call: CallView }) {
  return <article className="panel settings-note">
    <p><strong>{stateLabel[call.state]} ({call.state})</strong></p>
    <p>{call.model} · {money(call.counted_grosz)} zaliczone do budżetu</p>
    <p><small>{costNote(call)}</small></p>
    <small>Próba rozpoczęta: {trialDate(call.created_at)} · ID: {call.request_id}</small>
    {call.result ? <><h3>{call.result.statement}</h3><p>Odpowiedź modelu: {call.result.model_answer}</p>
      <p>Niezależny rachunek: {call.result.calculated_answer}</p>
      <p><strong>{mathLabel[call.result.math_status]} ({call.result.math_status})</strong></p>
      <p>Zakres: współczynniki, wynik i podstawienie; nie zatwierdzenie materiału ani ocena rozwiązania słownego.</p>
      {call.result.math_status === "REJECTED" && <p>Nie używaj tego wyniku jako gotowego zadania.
        Zachowano oryginalną odpowiedź modelu; nie została po cichu poprawiona.</p>}
      <p>{call.result.checks.join(" · ")}</p></> : <p>Brak sprawdzonego równania. Nie zastępujemy wyniku szablonem.</p>}
    {call.error_code && <p role="alert">Kod: {call.error_code}. Sprawdź rejestr; brak automatycznej ponownej wysyłki.</p>}
    <small>Tokeny wejścia: {call.input_tokens ?? "nieznane"}; wyjścia: {call.output_tokens ?? "nieznane"}.</small>
    <ImportTrial call={call} />
  </article>;
}
export function LiveHistory({ status }: { status: LiveStatus }) {
  return <section aria-label="Rejestr prób AI" style={{ marginTop: "1rem" }}>
    <h3>Ostatnie próby — trwały rejestr w bazie</h3>
    <p>Dzisiaj: {money(status.day_counted_grosz)} / {money(status.settings.day_limit_grosz)} ·
      Miesiąc: {money(status.month_counted_grosz)} / {money(status.settings.month_limit_grosz)}</p>
    <p>Kwoty obejmują wszystkie wpisy danego okresu oraz nierozstrzygnięte rezerwacje.
      Poniżej jest najwyżej 10 ostatnich prób — nie zawsze cała historia naliczeń.</p>
    {status.unresolved_grosz > 0 && <p role="status">Nierozstrzygnięte rezerwacje: {money(status.unresolved_grosz)}.
      Są już uwzględnione w powyższych sumach, również po zmianie dnia lub miesiąca.</p>}
    {status.calls.length === 0 ? <p>Brak prób. Odczyt rejestru nie wywołuje modelu.</p>
      : status.calls.map((call) => <LiveResult key={call.request_id} call={call} />)}
    <small>Kwoty są lokalnym oszacowaniem według skonfigurowanych stawek, zaokrąglonym w górę do grosza. To nie faktura dostawcy.</small>
  </section>;
}
