import type { CallView, LivePolicy, LiveStatus, TrialRequest, TrialResult } from "./ai-live-contract";
import { hasKeys, integer } from "./contract-values";
const uuid = (v: unknown): v is string => typeof v === "string" && /^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(v);
const hash = (v: unknown): v is string => typeof v === "string" && /^[a-f0-9]{64}$/.test(v);
const model = (v: unknown): v is string => typeof v === "string" && /^[a-z0-9][a-z0-9._:-]{0,99}$/.test(v) && !v.startsWith("sk-");
const text = (v: unknown, n = 250): v is string => typeof v === "string" && v.length <= n;
export function isLivePolicy(v: unknown): v is LivePolicy {
  return hasKeys(v, ["schema_version", "enabled", "model", "input_grosz_per_million", "output_grosz_per_million",
    "operation_limit_grosz", "day_limit_grosz", "month_limit_grosz", "max_output_tokens", "timeout_seconds"]) &&
    v.schema_version === "ai-live-policy-v1" && typeof v.enabled === "boolean" && (v.model === null || model(v.model)) &&
    integer(v.input_grosz_per_million, 0, 1000000) && integer(v.output_grosz_per_million, 0, 1000000) &&
    integer(v.operation_limit_grosz, 0, 1000) && integer(v.day_limit_grosz, 0, 10000) && integer(v.month_limit_grosz, 0, 100000) &&
    v.operation_limit_grosz <= v.day_limit_grosz && v.day_limit_grosz <= v.month_limit_grosz &&
    integer(v.max_output_tokens, 256, 2048) && integer(v.timeout_seconds, 5, 60) &&
    (!v.enabled || (v.model !== null && v.input_grosz_per_million > 0 && v.output_grosz_per_million > 0 && v.operation_limit_grosz > 0));
}
export function isTrialRequest(v: unknown): v is TrialRequest {
  return hasKeys(v, ["request_id", "difficulty", "policy_hash", "confirm_paid"]) && uuid(v.request_id) &&
    (v.difficulty === "P0" || v.difficulty === "P1") && hash(v.policy_hash) && v.confirm_paid === true;
}
function isResult(v: unknown): v is TrialResult {
  return hasKeys(v, ["statement", "model_answer", "calculated_answer", "math_status", "checks", "scope"]) &&
    text(v.statement) && text(v.model_answer, 80) && text(v.calculated_answer, 80) &&
    (v.math_status === "VERIFIED" || v.math_status === "REJECTED") && v.scope === "COEFFICIENTS_AND_ANSWER_ONLY" &&
    Array.isArray(v.checks) && v.checks.length === 3 && v.checks.every((c) => text(c));
}
export function isCallView(v: unknown): v is CallView {
  return hasKeys(v, ["request_id", "model", "difficulty", "state", "created_at", "reserved_grosz", "counted_grosz",
    "input_tokens", "output_tokens", "error_code", "result"]) && uuid(v.request_id) && model(v.model) &&
    (v.difficulty === "P0" || v.difficulty === "P1") && typeof v.state === "string" && ["PENDING", "COMPLETE", "FAILED", "UNKNOWN", "OVERRUN"].includes(v.state) &&
    typeof v.created_at === "string" && Number.isFinite(Date.parse(v.created_at)) &&
    integer(v.reserved_grosz, 0, 1000000000) && integer(v.counted_grosz, 0, 1000000000) &&
    (v.input_tokens === null || integer(v.input_tokens, 0, 2000000)) && (v.output_tokens === null || integer(v.output_tokens, 0, 2000000)) &&
    (v.error_code === null || (typeof v.error_code === "string" && /^[A-Z0-9_]{1,40}$/.test(v.error_code))) &&
    (v.result === null || isResult(v.result));
}
export function isLiveStatus(v: unknown): v is LiveStatus {
  return hasKeys(v, ["schema_version", "stage", "settings", "policy_hash", "key_present", "ready_for_trial", "reason",
    "reservation_grosz", "day_counted_grosz", "month_counted_grosz", "unresolved_grosz", "calls"]) &&
    v.schema_version === "ai-live-status-v1" && v.stage === "12b" && isLivePolicy(v.settings) && hash(v.policy_hash) &&
    typeof v.key_present === "boolean" && typeof v.ready_for_trial === "boolean" && text(v.reason) &&
    integer(v.reservation_grosz, 1, 1000000000) && integer(v.day_counted_grosz, 0, 1000000000) &&
    integer(v.month_counted_grosz, 0, 1000000000) && integer(v.unresolved_grosz, 0, 1000000000) &&
    Array.isArray(v.calls) && v.calls.length <= 10 && v.calls.every(isCallView) &&
    (!v.ready_for_trial || (v.settings.enabled && v.key_present));
}
