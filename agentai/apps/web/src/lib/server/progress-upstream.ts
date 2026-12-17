import { isProgress } from "../progress-validate";
import { isAllowedApiOrigin } from "../api-origin";
import { serviceHeaders } from "./local-request";
import { smallJson } from "./small-json";
import { failure, privateHeaders } from "./students-upstream";

export async function progressUpstream(id: string) {
  const origin = process.env.AGENTAI_API_ORIGIN ?? "http://127.0.0.1:8000";
  if (!isAllowedApiOrigin(origin, process.env.AGENTAI_CONTAINER_MODE === "1")) return failure(503, "Brak lokalnego API.");
  try {
    const response = await fetch(`${origin}/students/${id}/progress`, { method: "GET", cache: "no-store", redirect: "error",
      headers: { ...await serviceHeaders() }, signal: AbortSignal.timeout(15000) });
    if (response.headers.get("x-agentai-service") !== "agentai-api") { await response.body?.cancel(); return failure(502, "Odpowiedział inny serwis."); }
    if (!response.ok) {
      await response.body?.cancel();
      return failure(response.status === 404 ? 404 : response.status === 403 ? 403 : 503,
        response.status === 404 ? "Nie znaleziono ucznia." : "Nie potwierdzono odczytu wyników. Spróbuj odświeżyć.");
    }
    const data = await smallJson(response, 12 * 1024 * 1024);
    if (response.status !== 200 || !isProgress(data) || data.student.id !== id) return failure(502, "Nieprawidłowy raport ucznia.");
    return Response.json(data, { headers: privateHeaders });
  } catch { return failure(503, "Nie udało się odczytać wyników. Brak połączenia nie oznacza braku ocen."); }
}
