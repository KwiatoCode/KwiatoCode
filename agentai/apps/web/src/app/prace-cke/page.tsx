import Link from "next/link";
import {WorkListPanel} from "@/components/cke-work/list";
export default function Page(){return <section className="module-page"><div className="page-heading"><div><p className="eyebrow">PRZYDZIAŁY · ODPOWIEDZI · OCENY</p><h1 className="page-title">Prace uczniów CKE</h1><p className="page-intro">Przejrzyj oddane odpowiedzi, przyznaj punkty i przekaż informację zwrotną. Wyniki zasilają panel ucznia i jego plan powtórek.</p></div><Link className="button primary" href="/bank-cke">Przygotuj zestaw w banku ↗</Link></div><WorkListPanel teacher/></section>;}
