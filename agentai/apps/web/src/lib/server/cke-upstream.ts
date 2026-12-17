import { isAllowedApiOrigin } from "../api-origin";
import { isSourceHistory, isSourcePage, pageMatches, sourceQuery } from "../cke-validate";
import type { SourceFilters } from "../cke-contract";
import { serviceHeaders } from "./local-request";
import { smallJson } from "./small-json";
import { failure, privateHeaders } from "./students-upstream";

export async function ckeUpstream(filters: SourceFilters | null, id?: string) {
  const origin = process.env.AGENTAI_API_ORIGIN ?? "http://127.0.0.1:8000";
  if (!isAllowedApiOrigin(origin, process.env.AGENTAI_CONTAINER_MODE === "1")) return failure(503, "Brak lokalnego API.");
  try {
    const suffix = filters ? sourceQuery(filters) : "/" + id;
    const response = await fetch(origin + "/cke/sources" + suffix, {
      method: "GET", cache: "no-store", redirect: "error", signal: AbortSignal.timeout(10000),
      headers: { ...await serviceHeaders() },
    });
    if (response.headers.get("x-agentai-service") !== "agentai-api") {
      await response.body?.cancel(); return failure(502, "Odpowiedział inny serwis.");
    }
    if (!response.ok) {
      await response.body?.cancel();
      return failure(response.status === 404 ? 404 : response.status === 403 ? 403 : 503,
        response.status === 404 ? "Nie znaleziono źródła." : "Nie potwierdzono odczytu katalogu CKE.");
    }
    const data = await smallJson(response, 1000000);
    if (response.status !== 200 || (filters ? !isSourcePage(data) || !pageMatches(data, filters) :
      !isSourceHistory(data) || data.source_id !== id)) return failure(502, "Nieprawidłowy katalog CKE.");
    return Response.json(data, { headers: privateHeaders });
  } catch { return failure(503, "Nie potwierdzono odczytu. Ponów próbę; błąd nie oznacza pustego katalogu."); }
}
