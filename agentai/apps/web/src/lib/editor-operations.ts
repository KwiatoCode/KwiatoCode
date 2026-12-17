import type { Worksheet } from "./generator-contract";
import type { Question } from "./question-contract";
import type { CurriculumQuestion } from "./curriculum-contract";
import type { ExamQuestion } from "./exam-contract";
import { isWorksheet } from "./generator-validate";

type EditableQuestion = Question | CurriculumQuestion | ExamQuestion;
export function copyDraft(source: Worksheet, title: string): Worksheet {
  const copy = structuredClone(source);
  copy.title = `${title.slice(0, 142).replace(/[\uD800-\uDBFF]$/u, "")} — kopia`;
  return copy;
}
export function reviseQuestions(source: Worksheet, questions: EditableQuestion[]): Worksheet {
  const maximum = source.schema_version === "worksheet-v1" ? 10 : 30;
  if (questions.length < 1 || questions.length > maximum) throw new Error(`Zachowaj od 1 do ${maximum} zadań.`);
  if (questions.some((question) => question.schema_version !== (source.schema_version === "worksheet-v3" ? "question-v3" : source.schema_version === "worksheet-v2" ? "question-v2" : "question-v1"))) throw Error("Nie można mieszać wersji formatu w jednej karcie.");
  const updated = { ...source, parameters: { ...source.parameters, count: questions.length },
    questions: questions.map((question, index) => ({ ...question, number: index + 1 })),
    total_points: questions.reduce((sum, q) => sum + q.points, 0),
    estimated_minutes: questions.reduce((sum, q) => sum + q.estimated_minutes, 0) };
  return updated as Worksheet;
}
export function editSolution(source: Worksheet, id: string, patch: Pick<EditableQuestion, "answer" | "solution_steps">): Worksheet {
  return reviseQuestions(source, source.questions.map((q) => q.id === id
    ? { ...q, answer: patch.answer, solution_steps: [...patch.solution_steps] } : q));
}
export function removeQuestion(source: Worksheet, id: string): Worksheet {
  return reviseQuestions(source, source.questions.filter((q) => q.id !== id));
}
export function replaceQuestion(source: Worksheet, id: string, batch: Worksheet): Worksheet {
  if (!isWorksheet(batch) || batch.schema_version !== source.schema_version || batch.parameters.difficulty !== source.parameters.difficulty)
    throw new Error("Zamiennik ma nieprawidłowy format lub poziom.");
  const original = source.questions.find((q) => q.id === id);
  if (!original) throw new Error("Nie ma już tego zadania w kopii.");
  const usedIds = new Set(source.questions.map((q) => q.id)), usedStatements = new Set(source.questions.map((q) => q.statement));
  const candidate = batch.questions.find((q) => !usedIds.has(q.id) && !usedStatements.has(q.statement) && q.skill_ids[0] === original.skill_ids[0] && q.answer_type === original.answer_type);
  if (!candidate) throw new Error("Brak nowego wariantu tego tematu w partii. Spróbuj ponownie.");
  return reviseQuestions(source, source.questions.map((q) => q.id === id ? structuredClone(candidate) : q));
}
