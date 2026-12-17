import type { PlanCreate, PlanPage, PlanRead } from "./study-plan-contract";
import { isPlan, isPlanPage } from "./study-plan-validate";
async function result(response: Response): Promise<unknown> {
  const data: unknown = await response.json();
  if (!response.ok) throw Error("Nie potwierdzono operacji. Sprawdź pola i historię; po błędzie zapisu ponów tę samą próbę.");
  return data;
}
export async function fetchPlans(id: string, offset: number, signal: AbortSignal): Promise<PlanPage> {
  const data = await result(await fetch(`/api/study-plans?student_id=${id}&offset=${offset}`, { cache: "no-store", signal }));
  if (!isPlanPage(data) || data.offset !== offset || data.items.some((p) => p.student_id !== id)) throw Error("Nieprawidłowa historia planów.");
  return data;
}
export async function savePlan(request: PlanCreate): Promise<PlanRead> {
  const data = await result(await fetch("/api/study-plans", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request), signal: AbortSignal.timeout(25000) }));
  if (!isPlan(data) || data.id !== request.request_id || data.student_id !== request.student_id ||
    data.content.parameters.start_date !== request.start_date || data.content.parameters.weeks !== request.weeks ||
    data.content.parameters.minutes_per_week !== request.minutes_per_week) throw Error("Zapis niepotwierdzony. Sprawdź historię planów.");
  return data;
}
