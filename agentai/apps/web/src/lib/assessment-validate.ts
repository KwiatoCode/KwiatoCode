import type { AnswerReport, AssessmentPage, AssessmentRead, GradedAnswer, SkillResult } from "./assessment-contract";
import { hasKeys, integer, text } from "./contract-values";
import { materialId } from "./material-validate";
import { isAnswer } from "./assessment-input";
import { gradeLabels, skillLabels } from "./assessment-labels";

function graded(value: unknown, mode: "linear" | "curriculum" | "exam"): value is GradedAnswer {
  if (!hasKeys(value, ["question_id", "answer", "assistance", "seconds", "error_kind", "number", "statement", "expected_answer", "skill_id", "grade"])) return false;
  const { number, statement, expected_answer, skill_id, grade, ...answer } = value;
  return isAnswer(answer, mode === "linear" ? 80 : 300) && integer(number, 1, mode === "linear" ? 10 : 30) && text(statement, mode === "exam" ? 1800 : mode === "curriculum" ? 1000 : 250) && text(expected_answer, mode === "linear" ? 80 : 300) &&
    typeof skill_id === "string" && Object.hasOwn(skillLabels, skill_id) && skill_id.startsWith(mode === "exam" ? "exam." : mode === "curriculum" ? "catalog." : "linear-equations.") && typeof grade === "string" && Object.hasOwn(gradeLabels, grade);
}
function skill(value: unknown, maximum: number): value is SkillResult {
  return hasKeys(value, ["skill_id", "total", "correct", "incorrect", "unanswered", "unrecognized", "independent_correct"]) &&
    typeof value.skill_id === "string" && Object.hasOwn(skillLabels, value.skill_id) && integer(value.total, 1, maximum) &&
    ["correct", "incorrect", "unanswered", "unrecognized", "independent_correct"].every((name) => integer(value[name], 0, maximum));
}
function report(value: unknown): value is AnswerReport {
  if (!hasKeys(value, ["evaluator_version", "items", "skills"])) return false;
  const mode = value.evaluator_version === "exam-answers-v1" ? "exam" : value.evaluator_version === "curriculum-answers-v1" ? "curriculum" : "linear";
  const maximum = mode === "linear" ? 10 : 30;
  if ((mode === "linear" && value.evaluator_version !== "linear-answers-v1") ||
    !Array.isArray(value.items) || value.items.length < 1 || value.items.length > maximum || !value.items.every((item) => graded(item, mode)) ||
    !Array.isArray(value.skills) || !value.skills.every((item) => skill(item, maximum))) return false;
  const items = value.items, skills = value.skills;
  const ids = new Set(items.map((item) => item.skill_id));
  if (skills.length !== ids.size || new Set(skills.map((item) => item.skill_id)).size !== ids.size ||
      new Set(items.map((item) => item.question_id)).size !== items.length || items.some((item, i) => item.number !== i + 1)) return false;
  return skills.every((row) => {
    const group = items.filter((item) => item.skill_id === row.skill_id);
    return group.length === row.total && row.correct === group.filter((a) => a.grade === "CORRECT").length &&
      row.incorrect === group.filter((a) => a.grade === "INCORRECT").length && row.unanswered === group.filter((a) => a.grade === "UNANSWERED").length &&
      row.unrecognized === group.filter((a) => a.grade === "UNRECOGNIZED").length &&
      row.independent_correct === group.filter((a) => a.grade === "CORRECT" && a.assistance === "INDEPENDENT").length;
  });
}
export function isAssessment(value: unknown): value is AssessmentRead {
  return hasKeys(value, ["id", "material_id", "student_id", "created_at", "material_title", "student_pseudonym", "report"]) &&
    materialId(value.id) && materialId(value.material_id) && materialId(value.student_id) && typeof value.created_at === "string" &&
    Number.isFinite(Date.parse(value.created_at)) && text(value.material_title, 150) && text(value.student_pseudonym, 80) && report(value.report);
}
export function isAssessmentPage(value: unknown): value is AssessmentPage {
  return hasKeys(value, ["items", "total", "offset", "limit"]) && value.limit === 10 && integer(value.total, 0, Number.MAX_SAFE_INTEGER) &&
    integer(value.offset, 0, 1000000) && Array.isArray(value.items) && value.items.every(isAssessment) && value.items.length <= 10 &&
    value.items.length <= Math.max(0, value.total - value.offset) && new Set(value.items.map((item) => item.id)).size === value.items.length;
}
