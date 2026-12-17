import { readImported } from "../ai-material";
import { isAllowedApiOrigin } from "../api-origin";
import { serviceHeaders } from "./local-request";
import { smallJson } from "./small-json";
import { failure, privateHeaders } from "./students-upstream";

export async function importUpstream(callId: string): Promise<Response> {
  const origin = process.env.AGENTAI_API_ORIGIN ?? "http://127.0.0.1:8000";
  if (!isAllowedApiOrigin(origin, process.env.AGENTAI_CONTAINER_MODE === "1")) return failure(503, "Brak połączenia z lokalnym API.");
  try {
    const response = await fetch(`${origin}/ai/live/trials/${callId}/material`, {
      method: "POST", headers: { "Content-Type": "application/json", ...await serviceHeaders() },
      body: JSON.stringify({ confirmed: true }), redirect: "error", cache: "no-store", signal: AbortSignal.timeout(12000),
    });
    if (response.headers.get("x-agentai-service") !== "agentai-api") {
      await response.body?.cancel(); return failure(502, "Odpowiedział inny serwis.");
    }
    if (!response.ok) {
      await response.body?.cancel();
      const status = [400, 403, 404, 409, 422].includes(response.status) ? response.status : 503;
      return failure(status, "Import niepotwierdzony lub zablokowany. Nie uruchomiono nowej próby AI.");
    }
    if (![200, 201].includes(response.status)) { await response.body?.cancel(); return failure(502, "Nieprawidłowy status zapisu."); }
    const material = await readImported(await smallJson(response, 64000), callId);
    return Response.json(material, { status: response.status, headers: privateHeaders });
  } catch { return failure(503, "Nie potwierdzono importu. Ponów import tej samej próby; nie uruchamiaj modelu."); }
}
