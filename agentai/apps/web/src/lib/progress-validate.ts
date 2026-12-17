import type { StudentProgress } from "./progress-contract";
import { hasKeys } from "./contract-values";
import { isAssessment } from "./assessment-validate";
import { isStudent } from "./students-validate";
import { summarizeProgress } from "./progress-summary";

export function isProgress(value: unknown): value is StudentProgress {
  if (!hasKeys(value, ["schema_version", "generated_at", "window_limit", "has_older_records", "student", "assessments", "skills"]) ||
    value.schema_version !== "student-progress-v1" || value.window_limit !== 50 || typeof value.has_older_records !== "boolean" ||
    typeof value.generated_at !== "string" || !Number.isFinite(Date.parse(value.generated_at)) || !isStudent(value.student) ||
    !Array.isArray(value.assessments) || value.assessments.length > 50 || !value.assessments.every(isAssessment) ||
    !Array.isArray(value.skills) || value.skills.length < 2 || value.skills.length > 162) return false;
  const { student, assessments, skills } = value;
  if (assessments.some((a) => a.student_id !== student.id) || new Set(assessments.map((a) => a.id)).size !== assessments.length ||
    (value.has_older_records && assessments.length !== 50)) return false;
  if (assessments.some((a, i) => i > 0 && Date.parse(a.created_at) > Date.parse(assessments[i - 1].created_at))) return false;
  const summary = summarizeProgress(assessments);
  return skills.length === summary.length && summary.every((expected, i) => {
    const actual: unknown = skills[i];
    return hasKeys(actual, Object.keys(expected)) && Object.entries(expected).every(([key, number]) => actual[key] === number);
  });
}
