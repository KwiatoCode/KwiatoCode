import type { Metadata } from "next";
import { internetMode } from "@/lib/server/access-config";
import { StudentWorkspace } from "@/components/students/student-workspace";
import styles from "@/components/students/students.module.css";

export const metadata: Metadata = { title: "Uczniowie" };
export default function Page() {
  return <section className="module-page">
    <p className="eyebrow">TWÓJ PANEL / UCZNIOWIE</p><h1 className="page-title">Każdy uczeń, własny cel.</h1>
    <p className="page-intro">Dodaj profil, ustal cel maturalny i czas na naukę. Dane zapisujemy w lokalnej bazie.</p>
    <p className={styles.notice}>{internetMode() ? "Profile i wyniki są przypisane do Twojego konta nauczyciela. Używaj pseudonimów zamiast nazwisk." : "Tryb lokalny bez logowania — używaj profili testowych."}</p>
    <StudentWorkspace />
  </section>;
}
