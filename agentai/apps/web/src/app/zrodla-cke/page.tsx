import Link from "next/link";
import type { Metadata } from "next";
import { SourceLibrary } from "@/components/cke/source-library";
export const metadata: Metadata = { title: "Źródła CKE" };
export default function Page() {
 return <section className="module-page"><div className="page-heading"><div><p className="eyebrow">BIBLIOTEKA EGZAMINACYJNA</p><h1 className="page-title">Źródła CKE</h1><p className="page-intro">Arkusze, zasady oceniania i informatory z oficjalnych publikacji CKE oraz OKE. Znajdź materiał do kolejnej lekcji lub powtórki.</p></div><Link className="button secondary" href="/generator">Przejdź do generatora ↗</Link></div>
 <div className="summary-strip" aria-label="Zakres źródeł"><div><strong>2003–2026</strong><small>roczniki dokumentów w katalogu</small></div><div><strong>3 formuły</strong><small>2002 · 2015 · 2023</small></div><div><strong>Poziom podstawowy</strong><small>matematyka · arkusze i rozwiązania</small></div></div>
 <p className="quiet-note">Zbiór jest niekompletny. Historyczne arkusze mogą wykraczać poza obecne wymagania. Źródła otwierają się w nowej karcie; zasady oceniania zawierają odpowiedzi.</p><SourceLibrary />
 </section>;
}
