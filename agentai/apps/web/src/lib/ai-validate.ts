import type { AIPolicy, AIStatus } from "./ai-contract";
import { hasKeys, integer } from "./contract-values";

export function isAIPolicy(value: unknown): value is AIPolicy {
  if (!hasKeys(value, ["schema_version", "planned_provider", "planned_model", "allow_paid_calls",
    "currency", "operation_limit_grosz", "day_limit_grosz", "month_limit_grosz",
    "max_output_tokens", "timeout_seconds", "max_retries"])) return false;
  const model = value.planned_model;
  return value.schema_version === "ai-policy-v1" && value.planned_provider === "openai" &&
    (model === null || (typeof model === "string" && model.length <= 100 &&
      /^[a-z0-9][a-z0-9._:-]*$/.test(model) && !model.startsWith("sk-"))) &&
    value.allow_paid_calls === false && value.currency === "PLN" && value.max_retries === 0 &&
    integer(value.operation_limit_grosz, 0, 100000) && integer(value.day_limit_grosz, 0, 1000000) &&
    integer(value.month_limit_grosz, 0, 10000000) &&
    value.operation_limit_grosz <= value.day_limit_grosz &&
    value.day_limit_grosz <= value.month_limit_grosz &&
    integer(value.max_output_tokens, 256, 8192) && integer(value.timeout_seconds, 5, 120);
}

export function isAIStatus(value: unknown): value is AIStatus {
  return hasKeys(value, ["schema_version", "stage", "active_provider", "integration_status",
    "remote_calls_enabled", "settings"]) && value.schema_version === "ai-status-v1" &&
    value.stage === "12a" && value.active_provider === "mock" &&
    value.integration_status === "CONFIG_ONLY" && value.remote_calls_enabled === false &&
    isAIPolicy(value.settings);
}
