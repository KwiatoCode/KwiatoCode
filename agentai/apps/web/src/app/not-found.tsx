import Link from "next/link";
export default function NotFound() {
  return <section className="empty-state panel"><p className="eyebrow">404</p>
    <h1 className="page-title">Nie ma takiej strony</h1>
    <p>Wróć do pulpitu i wybierz moduł z menu.</p>
    <Link href="/" className="button primary">Wróć do pulpitu</Link>
  </section>;
}
