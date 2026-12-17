import type { SessionChange } from "../plan-progress-contract";
import { isPlanProgress, receiptMatches } from "../plan-progress-validate";
import { isAllowedApiOrigin } from "../api-origin";
import { serviceHeaders } from "./local-request";
import { smallJson } from "./small-json";
import { failure, privateHeaders } from "./students-upstream";
export async function planProgressUpstream(method: "GET" | "POST", id: string, body?: SessionChange) {
  const origin = process.env.AGENTAI_API_ORIGIN ?? "http://127.0.0.1:8000";
  if (!isAllowedApiOrigin(origin, process.env.AGENTAI_CONTAINER_MODE === "1")) return failure(503, "Brak lokalnego API.");
  try {
    const response = await fetch(`${origin}/study-plans/${id}/progress`, { method, cache: "no-store", redirect: "error",
      headers: { "Content-Type": "application/json", ...await serviceHeaders() },
      signal: AbortSignal.timeout(20000), body: body ? JSON.stringify(body) : undefined });
    if (response.headers.get("x-agentai-service") !== "agentai-api") { await response.body?.cancel(); return failure(502, "Odpowiedział inny serwis."); }
    if (!response.ok) {
      await response.body?.cancel();
      const messages: Record<number, string> = { 403: "Dostęp zablokowany.", 404: "Nie znaleziono planu.",
        409: "Stan lub ID zapisu się zmienił. Odczytaj aktualne statusy przed kolejną decyzją.", 422: "Nieprawidłowa sesja lub potwierdzenie." };
      return failure(response.status in messages ? response.status : 503, messages[response.status] ?? "Brak potwierdzenia operacji.");
    }
    const data = await smallJson(response, 16000);
    if (method === "GET" ? response.status !== 200 || !isPlanProgress(data) || data.plan_id !== id :
      !body || ![200, 201].includes(response.status) || !receiptMatches(data, id, body)) return failure(502, "Niespójne potwierdzenie realizacji.");
    return Response.json(data, { status: response.status, headers: privateHeaders });
  } catch { return failure(503, "Zapis lub odczyt niepotwierdzony. Ponów tę samą operację, nie kolejną zmianę."); }
}
