import type { LinearEquationSpec, Question, ScoringCriterion } from "./question-contract";
import { hasKeys, integer, text } from "./contract-values";

function isSpec(value: unknown): value is LinearEquationSpec {
  if (!hasKeys(value, ["kind", "variable", "domain", "a", "b", "c"])) return false;
  return value.kind === "LINEAR_EQUATION" && value.variable === "x" && value.domain === "REAL" &&
    integer(value.a, -9, 9) && value.a !== 0 && integer(value.b, -9, 9) && value.b !== 0 && integer(value.c, -99, 99);
}
function isCriterion(value: unknown): value is ScoringCriterion {
  return hasKeys(value, ["criterion", "points"]) && text(value.criterion, 250) && integer(value.points, 1, 2);
}
function statement(spec: LinearEquationSpec): string {
  const a = spec.a === 1 ? "x" : `${spec.a}x`.replace("-", "−");
  return `Rozwiąż równanie: ${a} ${spec.b > 0 ? "+" : "−"} ${Math.abs(spec.b)} = ${String(spec.c).replace("-", "−")}.`;
}
function origin(kind: unknown, refs: unknown): boolean {
  if (!Array.isArray(refs)) return false;
  if (kind === "ORIGINAL") return refs.length === 0;
  return kind === "GENERATED" && refs.length === 1 && typeof refs[0] === "string" &&
    /^ai-call:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(refs[0]);
}
export function isQuestion(value: unknown): value is Question {
  if (!hasKeys(value, ["schema_version", "id", "number", "difficulty", "skill_ids", "answer_type", "statement", "answer",
    "solution_steps", "points", "scoring_rubric", "estimated_minutes", "assumptions", "verification_spec", "source_kind",
    "source_refs", "template_version", "validator_status", "validator_version", "review_reason"])) return false;
  if (value.schema_version !== "question-v1" || value.answer_type !== "SHORT" ||
      typeof value.id !== "string" || !/^[0-9a-f]{8}-[0-9a-f]{4}-5[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(value.id) ||
      !integer(value.number, 1, 10) || !text(value.statement, 250) || !text(value.answer, 80) ||
      !isSpec(value.verification_spec)) return false;
  const p0 = value.verification_spec.a === 1;
  if (value.difficulty !== (p0 ? "P0" : "P1") || value.points !== (p0 ? 1 : 2) ||
      value.estimated_minutes !== (p0 ? 2 : 3) || value.statement !== statement(value.verification_spec)) return false;
  return Array.isArray(value.skill_ids) && value.skill_ids.length === 1 &&
    value.skill_ids[0] === (p0 ? "linear-equations.one-step" : "linear-equations.two-step") &&
    Array.isArray(value.solution_steps) && value.solution_steps.length >= 1 && value.solution_steps.length <= 5 &&
    value.solution_steps.every((step) => text(step, 250)) &&
    Array.isArray(value.scoring_rubric) && value.scoring_rubric.length >= 1 && value.scoring_rubric.length <= 2 &&
    value.scoring_rubric.every(isCriterion) && value.scoring_rubric.reduce((sum, item) => sum + item.points, 0) === value.points &&
    Array.isArray(value.assumptions) && value.assumptions.length === 1 && value.assumptions[0] === "x ∈ ℝ" &&
    origin(value.source_kind, value.source_refs) &&
    value.template_version === "linear-v1" && value.validator_status === "REQUIRES_REVIEW" &&
    value.validator_version === null && value.review_reason === "NOT_YET_VALIDATED";
}
