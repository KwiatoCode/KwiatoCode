import { SessionProgress } from "./session-progress";
import type { PlanRead } from "@/lib/study-plan-contract";
import { activity } from "@/lib/study-plan-rules";
import { skillLabels } from "@/lib/assessment-labels";
import styles from "./plans.module.css";
const labels = { CHECK: "Krótka próba rozpoznawcza", PRACTICE: "Przećwicz przekształcenia", INDEPENDENCE: "Spróbuj samodzielnie", REVIEW: "Powtórka w innym przykładzie" };
const hints = { CHECK: "Brak rozpoznanych poprawnych lub błędnych odpowiedzi. Najpierw sprawdź zapis i podejmij krótką próbę.",
  PRACTICE: "W zapisanych próbach są błędne wyniki. Omów przykład, przećwicz kroki i sprawdź podstawieniem.",
  INDEPENDENCE: "Nie każda poprawna odpowiedź ma odnotowaną samodzielność. Spróbuj bez podpowiedzi; brak obserwacji nie oznacza braku umiejętności.",
  REVIEW: "W zapisanych próbach są poprawne samodzielne wyniki. Sprawdź tę samą metodę na zmienionych liczbach; nie jest to dowód opanowania działu." };
const date = (s: string) => s.split("-").reverse().join(".");
export function PlanCard({ plan }: { plan: PlanRead }) {
  const c = plan.content, b = c.basis;
  return <details className={styles.card}>
    <summary>{date(c.parameters.start_date)} – {date(c.end_date)} · {c.sessions.length} sesji · {c.parameters.minutes_per_week} min/tydzień</summary>
    <p>Propozycja dla: <strong>{c.student_pseudonym}</strong>. Zapis: {new Date(plan.created_at).toLocaleString("pl-PL", { timeZone: "Europe/Warsaw" })}.</p>
    <p>Podstawa: {b.assessment_ids.length} ocen, stan z {new Date(b.captured_at).toLocaleString("pl-PL", { timeZone: "Europe/Warsaw" })}.
      {b.has_older_records && " Starsze oceny istnieją, ale nie weszły do planu."}</p>
    {b.oldest_at && b.newest_at && <p>Oceny od {new Date(b.oldest_at).toLocaleDateString("pl-PL")} do {new Date(b.newest_at).toLocaleDateString("pl-PL")}. Sprawdź, czy nadal są aktualne.</p>}
    {!b.assessment_ids.length && <p className={styles.notice}>Brak ocen — to plan krótkich prób rozpoznawczych, nie rozpoznane braki ucznia.</p>}
    {b.skills.map((s) => <p key={s.skill_id}><strong>{skillLabels[s.skill_id]}:</strong> poprawne {s.correct}, błędne {s.incorrect}, puste {s.unanswered}, zapis do sprawdzenia {s.unrecognized}. {hints[activity(s)]}</p>)}
    {c.parameters.minutes_per_week > b.profile_minutes_per_week && <p className={styles.notice}>Wybrany czas przekracza {b.profile_minutes_per_week} min/tydzień zapisane w profilu. To Twoje ustawienie; profil nie został zmieniony.</p>}
    <div className={styles.table}><table><thead><tr><th>Termin</th><th>Minuty</th><th>Zakres</th><th>Propozycja pracy</th></tr></thead>
      <tbody>{c.sessions.map((s) => <tr key={s.number}><td>{date(s.date)}<small>Tydzień {s.week} · sesja {s.number}</small></td><td>{s.minutes}</td><td>{skillLabels[s.skill_id]}</td><td>{labels[s.activity]}</td></tr>)}</tbody></table></div>
    <p>W każdej sesji: przypomnij regułę, rozwiąż wybrane przykłady i sprawdź wynik podstawieniem. Dobierz liczbę zadań do czasu. Plan nie generuje ani nie wysyła materiałów.</p>
    <SessionProgress key={plan.id} plan={plan} />
    <p className={styles.note}>Dni mogą wypaść w weekend. To nie rezerwacja lekcji ani potwierdzenie wykonania. Nowe oceny nie zmieniają tego zapisu. ID: {plan.id}.</p>
  </details>;
}
