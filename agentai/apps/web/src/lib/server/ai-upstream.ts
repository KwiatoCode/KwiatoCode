import { isAllowedApiOrigin } from "../api-origin";
import { isAIStatus } from "../ai-validate";
import { serviceHeaders } from "./local-request";
import { smallJson } from "./small-json";

const headers = { "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" };
export function aiFailure(status: number, detail: string) {
  return Response.json({ detail }, { status, headers });
}
export async function aiUpstream(): Promise<Response> {
  const origin = process.env.AGENTAI_API_ORIGIN ?? "http://127.0.0.1:8000";
  if (!isAllowedApiOrigin(origin, process.env.AGENTAI_CONTAINER_MODE === "1")) {
    return aiFailure(503, "Nieprawidłowa konfiguracja lokalnego API.");
  }
  try {
    const upstream = await fetch(`${origin}/ai/status`, {
      method: "GET", headers: { ...await serviceHeaders() },
      cache: "no-store", redirect: "error", signal: AbortSignal.timeout(5000),
    });
    if (upstream.headers.get("x-agentai-service") !== "agentai-api") {
      await upstream.body?.cancel();
      return aiFailure(502, "Nieprawidłowa odpowiedź lokalnego API.");
    }
    if (!upstream.ok) {
      await upstream.body?.cancel();
      return aiFailure(upstream.status === 403 ? 403 : 503,
        "Nie można odczytać konfiguracji AI. Sprawdź lokalny plik ustawień i API.");
    }
    const data = await smallJson(upstream, 8192);
    if (upstream.status !== 200 || !isAIStatus(data)) {
      return aiFailure(502, "Odpowiedź konfiguracji nie pasuje do kontraktu.");
    }
    return Response.json(data, { headers });
  } catch { return aiFailure(503, "API nie odpowiada. Nie potwierdzono konfiguracji AI."); }
}
