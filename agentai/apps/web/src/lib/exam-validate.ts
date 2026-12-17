import type { ExamQuestion, ExamSpec } from "./exam-contract";
import { examSkillLabels } from "./generator-contract";
import { hasKeys, integer, text } from "./contract-values";

export const examSkillId = (value: unknown): value is string => typeof value === "string" && /^[a-z][a-z0-9_-]{0,79}$/.test(value) && Object.hasOwn(examSkillLabels, `exam.${value}`);
function isSpec(value: unknown): value is ExamSpec {
  if (!hasKeys(value, ["kind", "skill", "seed", "difficulty", "parameters"]) || value.kind !== "EXAM" ||
    !examSkillId(value.skill) || !integer(value.seed, 0, 999999999) || !["P0", "P1"].includes(String(value.difficulty)) ||
    !value.parameters || typeof value.parameters !== "object" || Array.isArray(value.parameters)) return false;
  const entries = Object.entries(value.parameters);
  return entries.length >= 1 && entries.length <= 20 && entries.every(([key, item]) =>
    /^[A-Za-z][A-Za-z0-9_]{0,39}$/.test(key) && integer(item, -1000000000, 1000000000));
}
export function isExamQuestion(value: unknown): value is ExamQuestion {
  if (!hasKeys(value, ["schema_version", "id", "number", "difficulty", "skill_ids", "answer_type", "statement", "answer",
    "solution_steps", "points", "scoring_rubric", "estimated_minutes", "assumptions", "verification_spec", "source_kind",
    "source_refs", "template_version", "validator_status", "validator_version", "review_reason"])) return false;
  if (value.schema_version !== "question-v3" || !["CHOICE", "TRUE_FALSE", "OPEN"].includes(String(value.answer_type)) || !isSpec(value.verification_spec) ||
    typeof value.id !== "string" || !/^[0-9a-f]{8}-[0-9a-f]{4}-5[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(value.id) ||
    !integer(value.number, 1, 30) || !text(value.statement, 1800) || !text(value.answer, 300) ||
    value.difficulty !== value.verification_spec.difficulty || !integer(value.points, 1, 4) ||
    !integer(value.estimated_minutes, 1, 12)) return false;
  return Array.isArray(value.skill_ids) && value.skill_ids.length === 1 && value.skill_ids[0] === `exam.${value.verification_spec.skill}` &&
    Array.isArray(value.solution_steps) && value.solution_steps.length >= 1 && value.solution_steps.length <= 5 &&
    value.solution_steps.every((step) => text(step, 1500)) &&
    Array.isArray(value.scoring_rubric) && value.scoring_rubric.length >= 1 && value.scoring_rubric.length <= 4 &&
    value.scoring_rubric.every((rule) => hasKeys(rule, ["criterion", "points"]) && text(rule.criterion, 250) && integer(rule.points, 1, 2)) &&
    value.scoring_rubric.reduce((sum, rule) => sum + rule.points, 0) === value.points &&
    Array.isArray(value.assumptions) && value.assumptions.length === 0 &&
    value.source_kind === "ORIGINAL" && Array.isArray(value.source_refs) && value.source_refs.length === 0 &&
    value.template_version === "exam-v1" && value.validator_status === "REQUIRES_REVIEW" &&
    value.validator_version === null && value.review_reason === "NOT_YET_VALIDATED";
}
