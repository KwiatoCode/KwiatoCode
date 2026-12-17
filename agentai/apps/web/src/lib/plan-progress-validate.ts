import type { ChangeReceipt, PlanProgress, SessionChange, SessionState } from "./plan-progress-contract";
import { hasKeys, integer } from "./contract-values";
import { materialId } from "./material-validate";
const stamp = (v: unknown): v is string => typeof v === "string" && Number.isFinite(Date.parse(v));
export const sessionStatuses = ["PLANNED", "DONE", "SKIPPED"] as const;
export function isSessionStatus(v: unknown): v is SessionChange["status"] { return sessionStatuses.some((s) => s === v); }
export function isSessionChange(v: unknown): v is SessionChange {
  return hasKeys(v, ["request_id", "session_number", "expected_revision", "status", "confirmed"]) &&
    materialId(v.request_id) && integer(v.session_number, 1, 12) && integer(v.expected_revision, 0, 2147483646) &&
    isSessionStatus(v.status) && v.confirmed === true;
}
function isState(v: unknown): v is SessionState {
  return hasKeys(v, ["number", "status", "revision", "marked_at"]) && integer(v.number, 1, 12) && isSessionStatus(v.status) &&
    integer(v.revision, 0, 2147483647) && (v.revision === 0 ? v.marked_at === null && v.status === "PLANNED" : stamp(v.marked_at));
}
export function isPlanProgress(v: unknown): v is PlanProgress {
  if (!hasKeys(v, ["schema_version", "plan_id", "student_id", "revision", "sessions"]) || v.schema_version !== "plan-progress-v1" ||
    !materialId(v.plan_id) || !materialId(v.student_id) || !integer(v.revision, 0, 2147483647) || !Array.isArray(v.sessions) ||
    ![3, 6, 9, 12].includes(v.sessions.length) || !v.sessions.every(isState)) return false;
  const versions = v.sessions.map((s) => s.revision).filter((r) => r > 0);
  return v.sessions.every((s, i) => s.number === i + 1) && Math.max(0, ...versions) === v.revision && new Set(versions).size === versions.length;
}
export function isChangeReceipt(v: unknown): v is ChangeReceipt {
  if (!hasKeys(v, ["request_id", "session_number", "status", "revision", "recorded_at", "progress"]) ||
    !materialId(v.request_id) || !integer(v.session_number, 1, 12) || !isSessionStatus(v.status) || !integer(v.revision, 1, 2147483647) ||
    !stamp(v.recorded_at) || !isPlanProgress(v.progress)) return false;
  const state = v.progress.sessions[v.session_number - 1];
  return !!state && state.revision >= v.revision && (state.revision !== v.revision || state.status === v.status && state.marked_at === v.recorded_at);
}
export function receiptMatches(v: unknown, planId: string, body: SessionChange): v is ChangeReceipt {
  return isChangeReceipt(v) && v.progress.plan_id === planId && v.request_id === body.request_id && v.session_number === body.session_number &&
    v.status === body.status && v.revision === body.expected_revision + 1;
}
export const statusLabels = { PLANNED: "Do zrobienia", DONE: "Wykonana", SKIPPED: "Pominięta" };
export function progressCounts(p: PlanProgress) {
  return { done: p.sessions.filter((s) => s.status === "DONE").length,
    skipped: p.sessions.filter((s) => s.status === "SKIPPED").length, planned: p.sessions.filter((s) => s.status === "PLANNED").length };
}
