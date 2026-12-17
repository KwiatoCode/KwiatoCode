import Link from "next/link";
import { Icon, type IconName } from "./icon";

type Props = {
  title: string;
  description: string;
  icon: IconName;
  features: readonly string[];
};
export function ModulePlaceholder({ title, description, icon, features }: Props) {
  return (
    <section className="module-page">
      <p className="eyebrow">TWÓJ PANEL / {title.toLocaleUpperCase("pl-PL")}</p>
      <h1 className="page-title">{title}</h1>
      <p className="page-intro">{description}</p>
      <div className="empty-state panel">
        <span className="large-icon"><Icon name={icon} width="32" height="32" /></span>
        <span className="badge">Kolejny etap</span>
        <h2>To miejsce czeka na swoją funkcję</h2>
        <p>Na razie działa nawigacja i układ panelu. Ten moduł nie zapisuje danych
          ani nie wykonuje operacji — dołożymy je osobno.</p>
        <div className="feature-list" aria-label="Planowane funkcje">
          {features.map((feature) => (
            <span key={feature}><Icon name="lock" width="16" height="16" />{feature}</span>
          ))}
        </div>
        <Link className="button secondary" href="/">Wróć do pulpitu <Icon name="arrow" /></Link>
      </div>
    </section>
  );
}
