import type { MaterialCreate, MaterialPage, MaterialRead, MaterialSummary } from "./material-contract";
import { hasKeys, integer, text } from "./contract-values";
import { isWorksheet } from "./generator-validate";
import { isMathReport } from "./validation-validate";
import { validApproval } from "./approval-validate";
import { contentHash } from "./validation-hash";

export const materialId = (id: unknown): id is string => typeof id === "string" &&
  /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(id);
export function materialTitle(value: unknown): value is string {
  return text(value, 150) && !/[<>\p{C}]/u.test(value);
}
export function isMaterialCreate(value: unknown): value is MaterialCreate {
  return hasKeys(value, ["request_id", "title", "worksheet"]) && materialId(value.request_id) &&
    materialTitle(value.title) && isWorksheet(value.worksheet) && value.worksheet.provider !== "ai-import";
}
const summaryKeys = ["id", "title", "status", "created_at", "validation_status", "question_count"];
function summaryFields(value: Record<string, unknown>): boolean {
  return materialId(value.id) && materialTitle(value.title) && (value.status === "DRAFT" || value.status === "READY" && value.validation_status === "VERIFIED") &&
    typeof value.created_at === "string" && Number.isFinite(Date.parse(value.created_at)) &&
    typeof value.validation_status === "string" && ["VERIFIED", "REJECTED", "REQUIRES_REVIEW"].includes(value.validation_status) &&
    integer(value.question_count, 1, 30);
}
export function isMaterialSummary(value: unknown): value is MaterialSummary {
  return hasKeys(value, summaryKeys) && summaryFields(value);
}
export function isMaterialPage(value: unknown): value is MaterialPage {
  return hasKeys(value, ["items", "total", "offset", "limit"]) && integer(value.total, 0, Number.MAX_SAFE_INTEGER) &&
    integer(value.offset, 0, 1000000) && integer(value.limit, 1, 20) && Array.isArray(value.items) &&
    value.items.every(isMaterialSummary) && value.items.length <= value.limit && value.items.length <= value.total &&
    new Set(value.items.map((item) => item.id)).size === value.items.length;
}
export async function readMaterial(value: unknown, expected?: MaterialCreate | string): Promise<MaterialRead> {
  if (!hasKeys(value, [...summaryKeys, "content"]) || !summaryFields(value) ||
      !hasKeys(value.content, ["schema_version", "worksheet", "report", "approval"]) || value.content.schema_version !== "material-v1" ||
      !isWorksheet(value.content.worksheet) || !await isMathReport(value.content.report, value.content.worksheet)) {
    throw new Error("Materiał lub raport nie spełnia formatu danych.");
  }
  const result = value as unknown as MaterialRead;
  if (!await validApproval(result)) throw new Error("Brak spójnego potwierdzenia decyzji korepetytora.");
  if (result.question_count !== result.content.worksheet.questions.length || result.validation_status !== result.content.report.status ||
      (typeof expected === "string" && expected !== result.id)) throw new Error("Otrzymano inny materiał.");
  if (expected && typeof expected !== "string" && (result.id !== expected.request_id ||
      result.title !== expected.title.normalize("NFC").trim() ||
      await contentHash(result.content.worksheet) !== await contentHash(expected.worksheet))) {
    throw new Error("Potwierdzenie nie dotyczy zapisywanego szkicu.");
  }
  return result;
}
