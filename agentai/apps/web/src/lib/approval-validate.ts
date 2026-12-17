import type { ApprovalRequest, MaterialRead } from "./material-contract";
import { hasKeys } from "./contract-values";
import { contentHash } from "./validation-hash";

const digest = (value: unknown): value is string => typeof value === "string" && /^[0-9a-f]{64}$/.test(value);
export function isApprovalRequest(value: unknown): value is ApprovalRequest {
  return hasKeys(value, ["confirmed", "expected_hash"]) && value.confirmed === true && digest(value.expected_hash);
}
export function approvalHash(material: Pick<MaterialRead, "id" | "title" | "content">) {
  return contentHash({ id: material.id, title: material.title,
    worksheet: material.content.worksheet, report: material.content.report });
}
export async function validApproval(material: MaterialRead): Promise<boolean> {
  const receipt: unknown = material.content.approval;
  if (material.status === "DRAFT") return receipt === null;
  if (material.status !== "READY" || material.validation_status !== "VERIFIED" ||
      !hasKeys(receipt, ["schema_version", "status", "reviewer", "approved_at", "content_hash"])) return false;
  return receipt.schema_version === "approval-v1" && receipt.status === "APPROVED" &&
    receipt.reviewer === "LOCAL_TUTOR" && typeof receipt.approved_at === "string" &&
    /(Z|[+-]\d{2}:\d{2})$/.test(receipt.approved_at) && Number.isFinite(Date.parse(receipt.approved_at)) &&
    digest(receipt.content_hash) && receipt.content_hash === await approvalHash(material);
}
