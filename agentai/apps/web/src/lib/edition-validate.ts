import type { Edition, StudentQuestion, TeacherQuestion } from "./edition-contract";
import { hasKeys, integer, text } from "./contract-values";
import { materialId } from "./material-validate";
export type Audience = "student" | "teacher";
const common = ["schema_version", "id", "instructions", "duration_minutes", "estimated_minutes", "total_points", "audience", "title", "questions"];
const legacyInstruction = "Rozwiąż równania w zbiorze liczb rzeczywistych. Zapisz obliczenia.";
const curriculumInstruction = "Rozwiąż zadania. Zapisz obliczenia i uzasadnienia.";
const examInstruction = "Rozwiąż zadania. W zadaniach otwartych zapisz obliczenia i uzasadnienia.";
type Mode = "legacy" | "curriculum" | "exam";
function isQuestion(value: unknown, audience: Audience, mode: Mode): value is StudentQuestion | TeacherQuestion {
  const expanded = mode !== "legacy", exam = mode === "exam";
  const keys = ["number", "statement", "points"];
  if (audience === "teacher") keys.push("answer", "solution_steps", "scoring_rubric");
  if (!hasKeys(value, keys) || !integer(value.number, 1, expanded ? 30 : 10) ||
      !text(value.statement, exam ? 1800 : expanded ? 1000 : 500) || !integer(value.points, 1, exam ? 4 : 2)) return false;
  if (audience === "student") return true;
  if (!text(value.answer, expanded ? 300 : 150) || !Array.isArray(value.solution_steps) || value.solution_steps.length < 1 || value.solution_steps.length > 5 ||
      !value.solution_steps.every((step) => text(step, expanded ? 1500 : 250))) return false;
  if (!Array.isArray(value.scoring_rubric) || value.scoring_rubric.length < 1 || value.scoring_rubric.length > (exam ? 4 : 5)) return false;
  let total = 0;
  for (const rule of value.scoring_rubric) {
    if (!hasKeys(rule, ["criterion", "points"]) || !text(rule.criterion, 250) || !integer(rule.points, 1, 2)) return false;
    total += rule.points;
  }
  return total === value.points;
}
export function readEdition(value: unknown, id: string, audience: Audience): Edition {
  if (!hasKeys(value, common)) throw Error("Invalid edition");
  const mode: Mode = value.instructions === examInstruction ? "exam" : value.instructions === curriculumInstruction ? "curriculum" : "legacy";
  const expanded = mode !== "legacy", exam = mode === "exam";
  const studentTitle = exam ? "Matematyka — zadania maturalne" : expanded ? "Matematyka — karta pracy" : "Równania liniowe — karta pracy";
  if (value.schema_version !== "edition-v1" || !materialId(id) || value.id !== id ||
      value.audience !== (audience === "student" ? "STUDENT" : "TEACHER") || !text(value.title, 150) ||
      (audience === "student" && value.title !== studentTitle) ||
      (!expanded && value.instructions !== legacyInstruction) ||
      !integer(value.duration_minutes, 5, expanded ? 180 : 90) || !integer(value.estimated_minutes, 1, exam ? 360 : expanded ? 240 : 50) || !integer(value.total_points, 1, expanded ? 120 : 20) ||
      !Array.isArray(value.questions) || value.questions.length < 1 || value.questions.length > (expanded ? 30 : 10)) throw Error("Invalid edition");
  let total = 0;
  for (const [index, question] of value.questions.entries()) {
    if (!isQuestion(question, audience, mode) || question.number !== index + 1) throw Error("Invalid question");
    total += question.points;
  }
  if (total !== value.total_points) throw Error("Invalid score");
  return value as unknown as Edition;
}
