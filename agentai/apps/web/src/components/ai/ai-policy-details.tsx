import type { AIStatus } from "@/lib/ai-contract";

const money = (grosz: number) => new Intl.NumberFormat("pl-PL", {
  style: "currency", currency: "PLN",
}).format(grosz / 100);

export function AiPolicyDetails({ status }: { status: AIStatus }) {
  const s = status.settings;
  const rows = [
    ["Aktywny generator", "Lokalne szablony — bez AI"],
    ["Wywołania płatne", "Zablokowane w Etapie 12a"],
    ["Planowany dostawca", "OpenAI — jeszcze niepołączony"],
    ["Planowany model", s.planned_model ?? "Nie wybrano"],
    ["Planowany limit jednej operacji", money(s.operation_limit_grosz)],
    ["Planowany limit dzienny", money(s.day_limit_grosz)],
    ["Planowany limit miesięczny", money(s.month_limit_grosz)],
    ["Planowany limit odpowiedzi", `${s.max_output_tokens} tokenów`],
    ["Planowany czas oczekiwania", `${s.timeout_seconds} sekund`],
    ["Automatyczne ponawianie", "Wyłączone"],
  ];
  return <>
    <p role="status">Odczyt konfiguracji z API: OK. Model AI nie jest połączony.</p>
    <dl className="settings-list">{rows.map(([label, value]) =>
      <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
    <p>To zapis planowanych ustawień, nie licznik wydatków ani potwierdzenie dostępu do modelu.
      Rozliczanie zużycia i egzekwowanie budżetu dołączymy razem z płatnymi wywołaniami.</p>
  </>;
}
