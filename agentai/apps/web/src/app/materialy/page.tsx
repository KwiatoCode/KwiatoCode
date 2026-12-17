import Link from "next/link";
import type { Metadata } from "next";
import { MaterialLibrary } from "@/components/materials/material-library";
export const metadata: Metadata = { title: "Materiały" };
export default function Page() {
  return <section className="module-page"><p className="eyebrow">TWÓJ PANEL / MATERIAŁY</p>
    <h1 className="page-title">Twoje materiały</h1>
    <p className="page-intro">Materiały i raporty przechowywane w lokalnej bazie. Zapis nie jest zatwierdzeniem.</p>
    <p className="quiet-note">Zestawy z oryginalnych arkuszy znajdziesz osobno w <Link href="/bank-cke">Banku zadań CKE → Moje zestawy CKE</Link>.</p>
    <MaterialLibrary /></section>;
}
