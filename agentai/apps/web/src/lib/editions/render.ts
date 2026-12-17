import type { Edition, StudentQuestion, TeacherQuestion } from "../edition-contract";
import {inlineMath,statementHtml,mathStyle} from "../math-text";
import { embeddedMathFont } from "./math-font";
import { editionStyle } from "./style";
export const documentPolicy = "default-src 'none'; script-src 'none'; connect-src 'none'; style-src 'unsafe-inline'; font-src data:; base-uri 'none'; form-action 'none'";
export function examScoringNote(edition: Edition): string {
  return edition.audience === "TEACHER" && edition.instructions === "Rozwiąż zadania. W zadaniach otwartych zapisz obliczenia i uzasadnienia."
    ? "Kryteria są propozycją dla tego zadania. Uznaj również inne poprawne, równoważne metody rozwiązania; sam wynik nie oznacza pełnej punktacji."
    : "";
}
export function escapeHtml(text: string): string {
  const entities: Record<string, string> = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  return text.replace(/[&<>"']/g, (char) => entities[char]);
}
function task(question: StudentQuestion | TeacherQuestion, teacher: boolean): string {
  let content = `<div class="workspace${question.points > 2 ? " workspace-long" : ""}" aria-label="Miejsce na obliczenia"></div><p class="blank">Odpowiedź: ..................................................................</p>`;
  if (teacher && "answer" in question) {
    content = `<p class="answer">Odpowiedź: ${inlineMath(question.answer)}</p>` +
      `<ol class="steps">${question.solution_steps.map((step) => `<li>${inlineMath(step)}</li>`).join("")}</ol>` +
      `<div class="rubric"><strong>Propozycja punktacji:</strong>${question.scoring_rubric.map((rule) =>
        `<p>${rule.points} pkt — ${inlineMath(rule.criterion)}</p>`).join("")}</div>`;
  }
  return `<section class="task"><div class="task-head"><h2>Zadanie ${question.number}</h2><span class="points">${question.points} pkt</span></div>` +
    `<div class="statement exam-statement" aria-label="${escapeHtml(question.statement)}">${statementHtml(question.statement)}</div>${content}</section>`;
}
export function renderEdition(edition: Edition): string {
  const teacher = edition.audience === "TEACHER";
  const scoringNote = examScoringNote(edition);
  const label = teacher ? "WERSJA NAUCZYCIELA · Z ROZWIĄZANIAMI" : "WERSJA UCZNIA";
  const fields = teacher ? '<p>Rozwiązania i propozycja punktacji lokalnego szablonu.</p>' :
    '<div class="fields"><span>Imię / pseudonim: ........................................</span><span>Data: ........................</span></div>';
  return `<!doctype html><html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">` +
    `<meta http-equiv="Content-Security-Policy" content="${escapeHtml(documentPolicy)}"><meta name="referrer" content="no-referrer">` +
    `<title>${escapeHtml(edition.title)} — ${teacher ? "nauczyciel" : "uczeń"}</title><style>${embeddedMathFont}${editionStyle}${mathStyle}</style></head><body><main>` +
    `<div class="brand">AgentAI Korepetycje</div><div class="tag">${label}</div><h1>${escapeHtml(edition.title)}</h1>` +
    `<div class="meta"><span>Zadania: ${edition.questions.length}</span><span>Punkty: ${edition.total_points}</span>` +
    `<span>Plan: ${edition.duration_minutes} min</span><span>Szacowany czas: ${edition.estimated_minutes} min</span></div>` +
    `${fields}<p>${escapeHtml(edition.instructions)}</p>${scoringNote ? `<p class="scoring-note">${escapeHtml(scoringNote)}</p>` : ""}<div class="rule"></div>` +
    edition.questions.map((question) => task(question, teacher)).join("") +
    '<footer>Materiał autorski. Nie jest oficjalnym arkuszem CKE.<br>AgentAI Korepetycje · Matematyka · Wersja HTML</footer></main></body></html>';
}
