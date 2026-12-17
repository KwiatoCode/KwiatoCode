import type { AssessmentCreate, StudentAnswer } from "./assessment-contract";
import { hasKeys, integer } from "./contract-values";
import { materialId } from "./material-validate";
import { assistanceLabels, errorLabels } from "./assessment-labels";

export function isAnswer(value: unknown, maximumLength = 300): value is StudentAnswer {
  return hasKeys(value, ["question_id", "answer", "assistance", "seconds", "error_kind"]) && materialId(value.question_id) &&
    typeof value.answer === "string" && Array.from(value.answer).length <= maximumLength && !/[\u0000-\u001f\u007f]/u.test(value.answer) &&
    typeof value.assistance === "string" && Object.hasOwn(assistanceLabels, value.assistance) &&
    typeof value.error_kind === "string" && Object.hasOwn(errorLabels, value.error_kind) &&
    (value.seconds === null || integer(value.seconds, 0, 86400));
}
export function isAssessmentCreate(value: unknown): value is AssessmentCreate {
  return hasKeys(value, ["request_id", "student_id", "material_id", "expected_hash", "confirmed", "answers"]) &&
    materialId(value.request_id) && materialId(value.material_id) && materialId(value.student_id) &&
    typeof value.expected_hash === "string" && /^[a-f0-9]{64}$/.test(value.expected_hash) && value.confirmed === true &&
    Array.isArray(value.answers) && value.answers.length >= 1 && value.answers.length <= 30 && value.answers.every((answer) => isAnswer(answer)) &&
    new Set(value.answers.map((item) => item.question_id)).size === value.answers.length;
}
