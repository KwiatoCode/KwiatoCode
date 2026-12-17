import type { CallView, LiveStatus } from "./ai-live-contract";

export const money = (grosz: number) => (grosz / 100).toFixed(2).replace(".", ",") + " zł";
export const stateLabel: Record<CallView["state"], string> = {
  PENDING: "Próba rozpoczęta — oczekuje na wynik",
  COMPLETE: "Odebrano odpowiedź i zakończono próbę",
  FAILED: "Nie uzyskano poprawnego formatu równania",
  UNKNOWN: "Nie potwierdzono zakończenia próby",
  OVERRUN: "Przekroczono założenia kosztu — nowe próby zablokowane",
};
export const mathLabel = { VERIFIED: "Odpowiedź liczbowa poprawna", REJECTED: "Błędna odpowiedź — zadanie odrzucone" };

export function lastResponse(status: LiveStatus): CallView | null {
  return status.calls.filter((c) => c.model === status.settings.model && c.state === "COMPLETE" &&
    c.result !== null && c.input_tokens !== null && c.output_tokens !== null)
    .sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at))[0] ?? null;
}
export function trialDate(value: string): string {
  return new Intl.DateTimeFormat("pl-PL", { dateStyle: "short", timeStyle: "short", timeZone: "Europe/Warsaw" }).format(new Date(value));
}
export function costNote(call: CallView): string {
  return ["PENDING", "UNKNOWN", "OVERRUN"].includes(call.state)
    ? "Kwota nadal obciąża budżet jako nierozstrzygnięta próba; nie doliczaj ponownie rezerwacji."
    : "To kwota zaliczona do budżetu po zakończeniu próby, a nie dodatkowa opłata obok rezerwacji.";
}
