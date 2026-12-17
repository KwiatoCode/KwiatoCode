import { worksheetPayloadLimit } from "../worksheet-limits";
import { isAllowedApiOrigin } from "../api-origin";
import type { GenerationParameters } from "../generator-contract";
import { isWorksheet } from "../generator-validate";
import { serviceHeaders } from "./local-request";
import { smallJson } from "./small-json";

const headers = { "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" };
export function generatorFailure(status: number, detail: string) {
  return Response.json({ detail }, { status, headers });
}
export async function generatorUpstream(data: GenerationParameters): Promise<Response> {
  const origin = process.env.AGENTAI_API_ORIGIN ?? "http://127.0.0.1:8000";
  if (!isAllowedApiOrigin(origin, process.env.AGENTAI_CONTAINER_MODE === "1")) {
    return generatorFailure(503, "Nieprawidłowa konfiguracja połączenia z API.");
  }
  try {
    const authHeaders = await serviceHeaders();
    const upstream = await fetch(`${origin}/generation/preview`, {
      method: "POST", headers: { "Content-Type": "application/json", ...authHeaders },
      body: JSON.stringify(data), cache: "no-store", redirect: "error", signal: AbortSignal.timeout(8000),
    });
    if (upstream.headers.get("x-agentai-service") !== "agentai-api") {
      return generatorFailure(502, "Nieprawidłowa odpowiedź generatora.");
    }
    if (!upstream.ok) {
      await upstream.body?.cancel();
      if (upstream.status === 422) return generatorFailure(422, "Sprawdź parametry zestawu.");
      if (upstream.status === 403) return generatorFailure(403, "Lokalny dostęp do generatora jest zablokowany.");
      return generatorFailure(503, "Generator jest chwilowo niedostępny.");
    }
    const result = await smallJson(upstream, worksheetPayloadLimit);
    if (upstream.status !== 200 || !isWorksheet(result, data)) {
      return generatorFailure(502, "Odpowiedź nie pasuje do parametrów lub schematu szkicu.");
    }
    return Response.json(result, { headers });
  } catch { return generatorFailure(503, "Nie otrzymano szkicu. Sprawdź API i ponów generowanie."); }
}
