import type {Metadata} from "next";
import Link from "next/link";
import {BankWorkspace} from "@/components/cke-bank/bank-workspace";
export const metadata:Metadata={title:"Bank zadań CKE"};
export default function Page(){return <section className="module-page"><div className="page-heading"><div><p className="eyebrow">ORYGINALNE ARKUSZE · WŁASNE ZESTAWY</p><h1 className="page-title">Bank zadań CKE</h1><p className="page-intro">Wyszukaj zadania, obejrzyj oryginały z rysunkami i ułóż materiał na lekcję. Zapisz zestaw, sprawdź go i pobierz wydania ucznia oraz nauczyciela.</p></div><Link className="button secondary" href="/generator">Generator autorskich zadań ↗</Link></div><p className="quiet-note">Archiwum CKE/OKE jest niekompletne. Tematy są sugerowane automatycznie; historyczne zadania wymagają porównania z obecnym zakresem matury. Zadania i podzadania mogą częściowo się pokrywać.</p><BankWorkspace/></section>;}
