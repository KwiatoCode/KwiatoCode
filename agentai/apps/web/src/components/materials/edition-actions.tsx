import { PdfDownload } from "./pdf-download";
import styles from "./editions.module.css";
export function EditionActions({ id, approved }: { id: string; approved: boolean }) {
  return <section className={styles.box} aria-labelledby="edition-heading">
    <p className={styles.eyebrow}>07 / ODDZIELNE WERSJE</p>
    <h2 id="edition-heading">Dla ucznia i dla nauczyciela</h2>
    {!approved ? <p>Najpierw przejrzyj i zatwierdź materiał. Wersje HTML, PDF i DOCX są dostępne tylko dla zatwierdzonego zapisu.</p> : <>
      <div className={styles.grid}>
        <div><h3>Uczeń — bez rozwiązań</h3><p>Zadania i miejsce na obliczenia. Bez odpowiedzi, seeda i notatek korepetytora.</p>
          <a className="button secondary" href={`/materialy/${id}/uczen`} target="_blank" rel="noopener noreferrer">Otwórz wersję ucznia</a>
          <a className={styles.download} href={`/materialy/${id}/uczen?download=1`}>Pobierz HTML ucznia</a>
          <a className={styles.download} href={`/materialy/${id}/uczen/pdf`} target="_blank" rel="noopener noreferrer">Otwórz PDF ucznia</a>
          <PdfDownload id={id} audience="uczen" /><a className={styles.download} href={`/materialy/${id}/uczen/docx`}>Pobierz DOCX ucznia</a></div>
        <div><h3>Nauczyciel — z rozwiązaniami</h3><p>Te same zadania, odpowiedzi, kroki rozwiązania i propozycja punktacji.</p>
          <a className="button secondary" href={`/materialy/${id}/nauczyciel`} target="_blank" rel="noopener noreferrer">Otwórz wersję nauczyciela</a>
          <a className={styles.download} href={`/materialy/${id}/nauczyciel?download=1`}>Pobierz HTML nauczyciela</a>
          <a className={styles.download} href={`/materialy/${id}/nauczyciel/pdf`} target="_blank" rel="noopener noreferrer">Otwórz PDF nauczyciela</a>
          <PdfDownload id={id} audience="nauczyciel" /><a className={styles.download} href={`/materialy/${id}/nauczyciel/docx`}>Pobierz DOCX nauczyciela</a></div>
      </div>
      <p className={styles.note}>Udostępniaj wyłącznie pobrany plik ucznia, nie adres lokalnego panelu. Pliki HTML i PDF działają bez aplikacji.
        Tytuł ucznia jest neutralny — tytuł z Twoimi notatkami pozostaje w wersji nauczyciela. PDF ma format A4 i numerację stron. DOCX można edytować; zmieniony plik wymaga ponownego sprawdzenia.</p>
    </>}
  </section>;
}
