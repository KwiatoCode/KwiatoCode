import type { PlanCreate } from "../study-plan-contract";
import { isPlan, isPlanPage } from "../study-plan-validate";
import { isAllowedApiOrigin } from "../api-origin";
import { serviceHeaders } from "./local-request";
import { smallJson } from "./small-json";
import { failure, privateHeaders } from "./students-upstream";

export async function studyPlanUpstream(method: "GET" | "POST", query: string, body?: PlanCreate) {
  const origin = process.env.AGENTAI_API_ORIGIN ?? "http://127.0.0.1:8000";
  if (!isAllowedApiOrigin(origin, process.env.AGENTAI_CONTAINER_MODE === "1")) return failure(503, "Brak lokalnego API.");
  try {
    const response = await fetch(`${origin}/study-plans${query}`, { method, cache: "no-store", redirect: "error",
      headers: { "Content-Type": "application/json", ...await serviceHeaders() },
      signal: AbortSignal.timeout(20000), body: body ? JSON.stringify(body) : undefined });
    if (response.headers.get("x-agentai-service") !== "agentai-api") { await response.body?.cancel(); return failure(502, "Odpowiedział inny serwis."); }
    if (!response.ok) {
      await response.body?.cancel();
      const messages: Record<number, string> = { 403: "Dostęp zablokowany.", 404: "Nie znaleziono ucznia.",
        409: "ID dotyczy innego zapisu. Sprawdź historię planów.", 422: "Sprawdź datę, czas, liczbę tygodni i potwierdzenie." };
      return failure(response.status in messages ? response.status : 503, messages[response.status] ?? "Nie potwierdzono odczytu lub zapisu planu. Sprawdź historię.");
    }
    const data = await smallJson(response, 150000);
    if (method === "POST") {
      if (!body || ![200, 201].includes(response.status) || !isPlan(data) || data.id !== body.request_id || data.student_id !== body.student_id ||
        data.content.parameters.start_date !== body.start_date || data.content.parameters.weeks !== body.weeks ||
        data.content.parameters.minutes_per_week !== body.minutes_per_week) return failure(502, "Potwierdzenie nie dotyczy tego planu.");
    } else {
      const params = new URLSearchParams(query);
      if (response.status !== 200 || !isPlanPage(data) || data.offset !== Number(params.get("offset") ?? 0) ||
        data.items.some((p) => p.student_id !== params.get("student_id"))) return failure(502, "Nieprawidłowa historia planów.");
    }
    return Response.json(data, { status: response.status, headers: privateHeaders });
  } catch { return failure(503, "Brak potwierdzenia. Ponów ten sam zapis albo sprawdź historię, zanim utworzysz nowy plan."); }
}
