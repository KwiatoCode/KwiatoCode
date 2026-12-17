import { hasKeys, integer, text } from "./contract-values";
import { curriculumSkillId } from "./curriculum-validate";
import { examSkillId } from "./exam-validate";

export type GeneratorCatalogue = { version: "curriculum-v1"; areas: { id: string; title: string }[];
  skills: { id: string; area_id: string; title: string; max_count: number }[]; scope: "BASIC_TOPICS"; limitations: string[] };
export function isGeneratorCatalogue(value: unknown): value is GeneratorCatalogue {
  if (!hasKeys(value, ["version", "areas", "skills", "scope", "limitations"]) || value.version !== "curriculum-v1" || value.scope !== "BASIC_TOPICS" ||
    !Array.isArray(value.areas) || value.areas.length < 1 || value.areas.length > 30 ||
    !value.areas.every((area) => hasKeys(area, ["id", "title"]) && text(area.id, 80) && text(area.title, 200)) ||
    !Array.isArray(value.skills) || value.skills.length < 1 || value.skills.length > 120 ||
    !value.skills.every((skill) => hasKeys(skill, ["id", "area_id", "title", "max_count"]) && curriculumSkillId(skill.id) && text(skill.area_id, 80) && text(skill.title, 200) && integer(skill.max_count, 1, 30)) ||
    !Array.isArray(value.limitations) || value.limitations.length > 20 || !value.limitations.every((item) => text(item, 1000))) return false;
  const areas = new Set(value.areas.map((area) => area.id));
  return areas.size === value.areas.length && new Set(value.skills.map((skill) => skill.id)).size === value.skills.length &&
    value.skills.every((skill) => areas.has(skill.area_id));
}

export type ExamCatalogue = { version: "exam-v1"; areas: { id: string; title: string }[];
  skills: { id: string; area_id: string; title: string; max_count: number; format: "CHOICE" | "TRUE_FALSE" | "OPEN" }[];
  scope: "EXAM_PRACTICE"; limitations: string[] };
export function isExamCatalogue(value: unknown): value is ExamCatalogue {
  if (!hasKeys(value, ["version", "areas", "skills", "scope", "limitations"]) || value.version !== "exam-v1" || value.scope !== "EXAM_PRACTICE" ||
    !Array.isArray(value.areas) || value.areas.length < 1 || value.areas.length > 30 ||
    !value.areas.every((area) => hasKeys(area, ["id", "title"]) && text(area.id, 80) && text(area.title, 200)) ||
    !Array.isArray(value.skills) || value.skills.length < 1 || value.skills.length > 120 ||
    !value.skills.every((skill) => hasKeys(skill, ["id", "area_id", "title", "max_count", "format"]) && examSkillId(skill.id) && text(skill.area_id, 80) && text(skill.title, 200) && integer(skill.max_count, 1, 30) && ["CHOICE", "TRUE_FALSE", "OPEN"].includes(String(skill.format))) ||
    !Array.isArray(value.limitations) || value.limitations.length > 20 || !value.limitations.every((item) => text(item, 1000))) return false;
  const areas = new Set(value.areas.map((area) => area.id));
  return areas.size === value.areas.length && new Set(value.skills.map((skill) => skill.id)).size === value.skills.length &&
    value.skills.every((skill) => areas.has(skill.area_id));
}
