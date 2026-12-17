import { internetMode } from "@/lib/server/access-config";
import type { Metadata } from "next";
import { Icon } from "@/components/icon";
import { ApiStatus } from "@/components/api-status";
import { LivePanel } from "@/components/ai/live-panel";
import manifest from "../../../package.json";
export const metadata: Metadata = { title: "Ustawienia" };
const rows = [
  ["Materiały", "Katalog matematyki podstawowej; osobne wydania ucznia i nauczyciela"],
  ["Język", "Polski (pl-PL)"],
  ["Docelowa strefa czasu", "Europe/Warsaw"],
  ["Docelowa waluta", "PLN"],
  ["Interfejs", `Next.js ${manifest.dependencies.next} / React ${manifest.dependencies.react}`],
  ["Backend i baza danych", "FastAPI + PostgreSQL — lokalnie"],

  ["Generator materiałów", "Tematy z 13 działów; do 30 zadań, walidacja, zapis, zatwierdzanie, HTML/PDF/DOCX"],
  ["Generowanie AI", "Osobna płatna próba po świadomym włączeniu; nie pełny generator"],
  ["Automatyzacje", "Wyłączone — brak zadań w tle"],
];
export default function SettingsPage() {
  return (
    <section className="module-page">
      <p className="eyebrow">TWÓJ PANEL / USTAWIENIA</p>
      <h1 className="page-title">Ustawienia</h1>
      <p className="page-intro">Stan aplikacji, dostęp i kontrola płatnych prób AI.</p>
      <ApiStatus />
      <LivePanel />
      <div className="settings-grid" style={{ marginTop: "1.5rem" }}>
        <dl className="settings-list panel">
          {[["Dostęp", internetMode() ? "Logowanie przez HTTPS; osobne role nauczyciela i ucznia" : "Lokalny panel nauczyciela na tym komputerze"], ...rows].map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}
        </dl>
        <aside className="settings-note panel">
          <span className="large-icon"><Icon name="lock" width="28" height="28" /></span>
          <h2>Klucz API nie jest potrzebny</h2>
          <p>Generowanie z katalogu i eksporty działają bez modelu. Płatne próby AI korzystają z ustawień i limitów pokazanych powyżej.
            Materiały i profile zapisują się w bazie aplikacji.</p>
        </aside>
      </div>
    </section>
  );
}
