import { studentBounds, type StudentPage, type StudentRead } from "./students-contract";

function record(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}
const numericFields = ["exam_year", "target_percent", "lessons_per_week", "study_minutes_per_week"] as const;
const keys = ["id", "pseudonym", "created_at", ...numericFields];
export function isStudent(value: unknown): value is StudentRead {
  if (!record(value) || Object.keys(value).length !== keys.length || !keys.every((key) => key in value)) return false;
  if (typeof value.id !== "string" || !/^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/.test(value.id)) return false;
  if (typeof value.pseudonym !== "string" || !value.pseudonym.trim() || [...value.pseudonym].length > 80) return false;
  if (typeof value.created_at !== "string" || !Number.isFinite(Date.parse(value.created_at))) return false;
  return numericFields.every((key) => {
    const item = value[key];
    const bounds = studentBounds[key];
    return typeof item === "number" && Number.isInteger(item) && item >= bounds.minimum && item <= bounds.maximum;
  });
}
export function isStudentPage(value: unknown): value is StudentPage {
  if (!record(value) || Object.keys(value).length !== 4 || !Array.isArray(value.items)) return false;
  const { limit, offset, total } = value;
  if (typeof limit !== "number" || !Number.isInteger(limit) || limit < 1 || limit > 50) return false;
  if (typeof offset !== "number" || !Number.isInteger(offset) || offset < 0) return false;
  if (typeof total !== "number" || !Number.isInteger(total) || total < 0) return false;
  return value.items.length <= limit && value.items.length <= total && value.items.every(isStudent);
}
