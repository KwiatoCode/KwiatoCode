import type { HealthResponse } from "./health-contract";

export function isHealthResponse(value: unknown): value is HealthResponse {
  return typeof value === "object" && value !== null &&
    Object.keys(value).length === 1 && "status" in value && value.status === "ok";
}
