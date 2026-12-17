import { isAllowedApiOrigin } from "../api-origin";
import { isCallView, isLiveStatus } from "../ai-live-validate";
import type { TrialRequest } from "../ai-live-contract";
import { serviceHeaders } from "./local-request";
import { smallJson } from "./small-json";
const headers = { "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" };
export const liveFailure = (status: number, detail: string) => Response.json({ detail }, { status, headers });
export async function liveUpstream(operation: "status" | "trial", body?: TrialRequest): Promise<Response> {
  const origin = process.env.AGENTAI_API_ORIGIN ?? "http://127.0.0.1:8000";
  if (!isAllowedApiOrigin(origin, process.env.AGENTAI_CONTAINER_MODE === "1")) return liveFailure(503, "Nieprawidłowy adres lokalnego API.");
  try {
    const upstream = await fetch(`${origin}/ai/live/${operation}`, {
      method: body ? "POST" : "GET", body: body ? JSON.stringify(body) : undefined,
      headers: { ...await serviceHeaders(), "Content-Type": "application/json" },
      cache: "no-store", redirect: "error", signal: AbortSignal.timeout(body ? 75000 : 5000),
    });
    if (upstream.headers.get("x-agentai-service") !== "agentai-api") {
      await upstream.body?.cancel(); return liveFailure(502, "Nieprawidłowa odpowiedź API.");
    }
    if (!upstream.ok) {
      await upstream.body?.cancel();
      const status = [400, 403, 409, 422, 429].includes(upstream.status) ? upstream.status : 503;
      return liveFailure(status, status === 429 ? "Brak budżetu. Nie rozpoczęto nowej próby." :
        "Operacja nie została potwierdzona. Odśwież rejestr i konfigurację; nie zmieniaj identyfikatora próby.");
    }
    const data = await smallJson(upstream, 32768);
    if (upstream.status !== 200 || !(body ? isCallView(data) && data.request_id === body.request_id : isLiveStatus(data))) {
      return liveFailure(502, "Nieprawidłowy format wyniku. Sprawdź rejestr przed nową próbą.");
    }
    return Response.json(data, { headers });
  } catch { return liveFailure(503, "Nie potwierdzono wyniku. Nie ponawiaj z nowym ID; najpierw odśwież rejestr."); }
}
