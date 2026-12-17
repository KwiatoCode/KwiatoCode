import type { StudentProgress } from "@/lib/progress-contract";
import { ProgressSkillCard } from "./skill-card";
import styles from "./progress.module.css";
export function ProgressSummary({ data }: { data: StudentProgress }) {
  const count = data.assessments.length;
  const materials = new Set(data.assessments.map((a) => a.material_id)).size;
  return <section aria-labelledby="summary-title">
    <h2 id="summary-title">Co pokazują zapisane odpowiedzi?</h2>
    <div className={`panel ${styles.scope}`}>
      <strong>Uwzględnione oceny: {count} · Różne materiały: {materials}</strong>
      <p>{data.has_older_records ? "Pokazujemy 50 ostatnich ocen. Starsze istnieją, ale NIE wchodzą do tego podsumowania. Są dostępne w historii poszczególnych materiałów." : "Uwzględniono wszystkie oceny tego ucznia dostępne przy odczycie (maksymalnie 50)."}</p>
      <p className={styles.note}>Odczyt: {new Date(data.generated_at).toLocaleString("pl-PL", { timeZone: "Europe/Warsaw" })}. Cel z profilu: {data.student.target_percent}% — nie prognoza wyniku.</p>
    </div>
    {!count && <p className={styles.empty}>Brak zapisanych ocen. Otwórz zatwierdzony materiał i wybierz „Zapisz odpowiedzi ucznia / historia”. Brak danych nie oznacza wyniku 0%.</p>}
    <div className={styles.skills}>{data.skills.map((skill) => <ProgressSkillCard key={skill.skill_id} skill={skill} />)}</div>
    <p className={styles.note}>Podsumowanie liczy poprawne końcowe odpowiedzi, nie punkty egzaminacyjne. Tok rozumowania w zadaniach otwartych ocenia nauczyciel. Każda zapisana odpowiedź liczy się raz; kolejne rozwiązanie tego samego zadania liczy się ponownie. Wyniki opisują próby, nie liczbę opanowanych umiejętności. Nie porównujemy trudności kart, nie wystawiamy diagnozy całej matury ani prognozy. Podsumowanie obejmuje tematy obecne w tych kartach oraz starsze równania P0/P1. Brak tematu w historii nie oznacza jego opanowania ani nieopanowania.</p>
  </section>;
}
