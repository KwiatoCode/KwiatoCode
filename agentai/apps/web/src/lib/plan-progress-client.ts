import type { PlanRead } from "./study-plan-contract";
import type { ChangeReceipt, PlanProgress, SessionChange } from "./plan-progress-contract";
import { isPlanProgress, receiptMatches } from "./plan-progress-validate";
export class ProgressConflict extends Error {}
function forPlan(p: PlanProgress, plan: PlanRead): boolean {
  return p.plan_id === plan.id && p.student_id === plan.student_id && p.sessions.length === plan.content.sessions.length;
}
export async function fetchPlanProgress(plan: PlanRead): Promise<PlanProgress> {
  const response = await fetch(`/api/study-plans/${plan.id}/progress`, { cache: "no-store", signal: AbortSignal.timeout(25000) });
  const data: unknown = await response.json();
  if (!response.ok || !isPlanProgress(data) || !forPlan(data, plan)) throw Error("Nie potwierdzono odczytu realizacji.");
  return data;
}
export async function changeSession(plan: PlanRead, body: SessionChange): Promise<ChangeReceipt> {
  const response = await fetch(`/api/study-plans/${plan.id}/progress`, { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body), signal: AbortSignal.timeout(25000) });
  if (response.status === 409) throw new ProgressConflict("Odczytaj aktualny stan przed nową zmianą.");
  const data: unknown = await response.json();
  if (!response.ok || !receiptMatches(data, plan.id, body) || !forPlan(data.progress, plan)) throw Error("Zapis niepotwierdzony.");
  return data;
}
