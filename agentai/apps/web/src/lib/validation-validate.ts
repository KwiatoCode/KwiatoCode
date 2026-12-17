import type { MathCheck, MathReport, QuestionResult } from "./validation-contract";
import type { Worksheet } from "./generator-contract";
import { hasKeys, integer, text } from "./contract-values";
import { contentHash } from "./validation-hash";

const codes = ["STATEMENT", "DOMAIN", "ANSWER", "SUBSTITUTION", "STEPS", "RUBRIC"];
const statuses = ["VERIFIED", "REQUIRES_REVIEW", "REJECTED"];
const digest = (value: unknown): value is string => typeof value === "string" && /^[0-9a-f]{64}$/.test(value);
function aggregate(values: string[]): string {
  return values.includes("REJECTED") ? "REJECTED" : values.every((x) => x === "VERIFIED") ? "VERIFIED" : "REQUIRES_REVIEW";
}
function isCheck(value: unknown, index: number): value is MathCheck {
  return hasKeys(value, ["code", "status", "detail"]) && value.code === codes[index] &&
    typeof value.status === "string" && ["PASSED", "FAILED", "UNSUPPORTED"].includes(value.status) && text(value.detail, 250);
}
function isResult(value: unknown): value is QuestionResult {
  if (!hasKeys(value, ["question_id", "number", "content_hash", "status", "computed_answer", "checks"]) ||
      !text(value.question_id, 36) || !integer(value.number, 1, 30) || !digest(value.content_hash) ||
      typeof value.status !== "string" || !statuses.includes(value.status) || !text(value.computed_answer, 300) ||
      !Array.isArray(value.checks) || value.checks.length !== 6 || !value.checks.every(isCheck)) return false;
  const checks: MathCheck[] = value.checks;
  return value.status === aggregate(checks.map((c) => c.status === "FAILED" ? "REJECTED" : c.status === "PASSED" ? "VERIFIED" : "REQUIRES_REVIEW"));
}
export async function isMathReport(value: unknown, worksheet: Worksheet): Promise<boolean> {
  if (!hasKeys(value, ["schema_version", "validator_version", "worksheet_hash", "status", "approval_status", "results"]) ||
      value.schema_version !== "math-report-v1" || value.validator_version !== (worksheet.schema_version === "worksheet-v3" ? "exam-check-v1" : worksheet.schema_version === "worksheet-v2" ? "curriculum-check-v1" : "linear-check-v1") ||
      value.approval_status !== "UNAPPROVED" || !digest(value.worksheet_hash) ||
      !Array.isArray(value.results) || value.results.length !== worksheet.questions.length || !value.results.every(isResult)) return false;
  const results: QuestionResult[] = value.results;
  if (value.status !== aggregate(results.map((q) => q.status)) || value.worksheet_hash !== await contentHash(worksheet)) return false;
  for (const [index, result] of results.entries()) {
    const q = worksheet.questions[index];
    if (result.number !== q.number || result.question_id !== q.id || result.content_hash !== await contentHash(q)) return false;
  }
  return true;
}
export async function readMathReport(value: unknown, worksheet: Worksheet): Promise<MathReport> {
  if (!await isMathReport(value, worksheet)) throw new Error("Raport walidacji nie pasuje do aktualnej treści lub ma nieprawidłowy status.");
  return value as MathReport;
}
