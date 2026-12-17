import Link from "next/link";
import type { Metadata } from "next";
import { GeneratorWorkspace } from "@/components/generator/generator-workspace";
export const metadata: Metadata = { title: "Generator materiałów" };
export default function Page() {
 return <section className="module-page"><div className="page-heading"><div><p className="eyebrow">MATERIAŁY NA TWOICH ZASADACH</p><h1 className="page-title">Generator materiałów</h1><p className="page-intro">Dobierz tematy, ułóż zestaw i przygotuj kolejną lekcję. Odpowiedzi, rozwiązania i sprawdzenie matematyczne otrzymasz razem z zadaniami.</p></div><Link href="/bank-cke" className="button secondary">Wybierz zadania CKE ↗</Link></div>
 <div className="generator-steps" aria-label="Przygotowanie materiału"><span><b>1</b> Wybierz tematy</span><i aria-hidden="true">→</i><span><b>2</b> Sprawdź zestaw</span><i aria-hidden="true">→</i><span><b>3</b> Zatwierdź i pobierz</span></div><GeneratorWorkspace /></section>;
}
