import { generatorBounds, examBounds, type GenerationRequest, type MockQuestion, type MockWorksheet } from "./generator-contract";

import { hasKeys, text } from "./contract-values";
import { integer } from "./contract-values";
import { isQuestion } from "./question-validate";
import type { CurriculumGenerationRequest, CurriculumWorksheet, GenerationParameters, Worksheet } from "./generator-contract";
import { curriculumSkillId, isCurriculumQuestion } from "./curriculum-validate";
import { examSkillId, isExamQuestion } from "./exam-validate";
import type { ExamGenerationRequest, ExamWorksheet } from "./generator-contract";
import { curriculumBounds } from "./worksheet-limits";

export function isGenerationRequest(value: unknown): value is GenerationRequest {
  if (!hasKeys(value, ["topic", "kind", "difficulty", "count", "duration_minutes", "seed"])) return false;
  return value.topic === "LINEAR_EQUATIONS" && value.kind === "WORKSHEET" &&
    (value.difficulty === "P0" || value.difficulty === "P1") &&
    Object.entries(generatorBounds).every(([key, bounds]) => integer(value[key], bounds.minimum, bounds.maximum));
}
export function sameGeneration(left: GenerationRequest, right: GenerationRequest): boolean {
  return (Object.keys(left) as (keyof GenerationRequest)[]).every((key) => left[key] === right[key]);
}
export function isMockWorksheet(value: unknown, expected?: GenerationRequest): value is MockWorksheet {
  if (!hasKeys(value, ["schema_version", "template_version", "provider", "status", "title", "parameters",
    "total_points", "estimated_minutes", "questions"])) return false;
  if (value.schema_version !== "worksheet-v1" || value.template_version !== "linear-v1" || (value.provider !== "mock" && value.provider !== "ai-import") ||
      value.status !== "REQUIRES_REVIEW" || !text(value.title, 150) || !isGenerationRequest(value.parameters)) return false;
  if (expected && (value.provider !== "mock" || !sameGeneration(value.parameters, expected))) return false;
  if (!Array.isArray(value.questions) || value.questions.length !== value.parameters.count || !value.questions.every(isQuestion)) return false;
  const questions: MockQuestion[] = value.questions;
  const parameters = value.parameters;
  if (value.provider === "mock" && questions.some((q) => q.source_kind !== "ORIGINAL")) return false;
  if (value.provider === "ai-import" && (questions.length !== 1 || parameters.seed !== 0 ||
    questions.some((q) => q.source_kind !== "GENERATED"))) return false;
  return questions.every((q, index) => q.number === index + 1 && q.difficulty === parameters.difficulty) &&
    new Set(questions.map((q) => q.statement)).size === questions.length &&
    new Set(questions.map((q) => q.id)).size === questions.length &&
    value.total_points === questions.reduce((sum, q) => sum + q.points, 0) &&
    value.estimated_minutes === questions.reduce((sum, q) => sum + q.estimated_minutes, 0);
}

export function isCurriculumGenerationRequest(value: unknown): value is CurriculumGenerationRequest {
  return hasKeys(value, ["topic", "kind", "difficulty", "count", "duration_minutes", "seed", "skill_ids"]) &&
    value.topic === "BASIC_MATHEMATICS" && value.kind === "WORKSHEET" && (value.difficulty === "P0" || value.difficulty === "P1") &&
    Object.entries(curriculumBounds).every(([key, bounds]) => integer(value[key], bounds.minimum, bounds.maximum)) &&
    Array.isArray(value.skill_ids) && value.skill_ids.length >= 1 && value.skill_ids.length <= 120 && value.skill_ids.every(curriculumSkillId) &&
    new Set(value.skill_ids).size === value.skill_ids.length;
}
export function isGenerationParameters(value: unknown): value is GenerationParameters {
  return isGenerationRequest(value) || isCurriculumGenerationRequest(value) || isExamGenerationRequest(value);
}
export function isCurriculumWorksheet(value: unknown, expected?: CurriculumGenerationRequest): value is CurriculumWorksheet {
  if (!hasKeys(value, ["schema_version", "template_version", "provider", "status", "title", "parameters", "total_points", "estimated_minutes", "questions"]) ||
    value.schema_version !== "worksheet-v2" || value.template_version !== "curriculum-v1" || value.provider !== "curriculum" ||
    value.status !== "REQUIRES_REVIEW" || !text(value.title, 150) || !isCurriculumGenerationRequest(value.parameters) ||
    !Array.isArray(value.questions) || value.questions.length !== value.parameters.count || !value.questions.every(isCurriculumQuestion)) return false;
  const { parameters, questions } = value;
  if (expected && (parameters.topic !== expected.topic || parameters.kind !== expected.kind || parameters.difficulty !== expected.difficulty ||
    parameters.count !== expected.count || parameters.duration_minutes !== expected.duration_minutes || parameters.seed !== expected.seed ||
    parameters.skill_ids.length !== expected.skill_ids.length || parameters.skill_ids.some((skill, i) => skill !== expected.skill_ids[i]))) return false;
  return questions.every((q, index) => q.number === index + 1 && q.difficulty === parameters.difficulty && parameters.skill_ids.includes(q.verification_spec.skill)) &&
    new Set(questions.map((q) => q.id)).size === questions.length && new Set(questions.map((q) => q.statement)).size === questions.length &&
    integer(value.total_points, 1, 120) && value.total_points === questions.reduce((sum, q) => sum + q.points, 0) &&
    integer(value.estimated_minutes, 1, 240) && value.estimated_minutes === questions.reduce((sum, q) => sum + q.estimated_minutes, 0);
}
export function isWorksheet(value: unknown, expected?: GenerationParameters): value is Worksheet {
  if (expected?.topic === "EXAM_MATHEMATICS") return isExamWorksheet(value, expected);
  if (expected?.topic === "BASIC_MATHEMATICS") return isCurriculumWorksheet(value, expected);
  if (expected) return isMockWorksheet(value, expected);
  return isMockWorksheet(value) || isCurriculumWorksheet(value) || isExamWorksheet(value);
}
export function isExamGenerationRequest(value: unknown): value is ExamGenerationRequest {
  return hasKeys(value, ["topic", "kind", "difficulty", "count", "duration_minutes", "seed", "skill_ids"]) &&
    value.topic === "EXAM_MATHEMATICS" && value.kind === "WORKSHEET" && (value.difficulty === "P0" || value.difficulty === "P1") &&
    Object.entries(examBounds).every(([key, bounds]) => integer(value[key], bounds.minimum, bounds.maximum)) &&
    Array.isArray(value.skill_ids) && value.skill_ids.length >= 1 && value.skill_ids.length <= 120 && value.skill_ids.every(examSkillId) &&
    new Set(value.skill_ids).size === value.skill_ids.length;
}

export function isExamWorksheet(value: unknown, expected?: ExamGenerationRequest): value is ExamWorksheet {
  if (!hasKeys(value, ["schema_version", "template_version", "provider", "status", "title", "parameters", "total_points", "estimated_minutes", "questions"]) ||
    value.schema_version !== "worksheet-v3" || value.template_version !== "exam-v1" || value.provider !== "exam" ||
    value.status !== "REQUIRES_REVIEW" || !text(value.title, 150) || !isExamGenerationRequest(value.parameters) ||
    !Array.isArray(value.questions) || value.questions.length !== value.parameters.count || !value.questions.every(isExamQuestion)) return false;
  const { parameters, questions } = value;
  if (expected && (parameters.topic !== expected.topic || parameters.kind !== expected.kind || parameters.difficulty !== expected.difficulty ||
    parameters.count !== expected.count || parameters.duration_minutes !== expected.duration_minutes || parameters.seed !== expected.seed ||
    parameters.skill_ids.length !== expected.skill_ids.length || parameters.skill_ids.some((skill, i) => skill !== expected.skill_ids[i]))) return false;
  return questions.every((q, index) => q.number === index + 1 && q.difficulty === parameters.difficulty && parameters.skill_ids.includes(q.verification_spec.skill)) &&
    new Set(questions.map((q) => q.id)).size === questions.length && new Set(questions.map((q) => q.statement)).size === questions.length &&
    integer(value.total_points, 1, 120) && value.total_points === questions.reduce((sum, q) => sum + q.points, 0) &&
    integer(value.estimated_minutes, 1, 360) && value.estimated_minutes === questions.reduce((sum, q) => sum + q.estimated_minutes, 0);
}
