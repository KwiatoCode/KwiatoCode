import { worksheetPayloadLimit } from "../worksheet-limits";
import { isAllowedApiOrigin } from "../api-origin";
import type { Worksheet } from "../generator-contract";
import { readMathReport } from "../validation-validate";
import { serviceHeaders } from "./local-request";
import { smallJson } from "./small-json";

const headers = { "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" };
export function validationFailure(status: number, detail: string) {
  return Response.json({ detail }, { status, headers });
}
export async function validationUpstream(worksheet: Worksheet): Promise<Response> {
  const origin = process.env.AGENTAI_API_ORIGIN ?? "http://127.0.0.1:8000";
  if (!isAllowedApiOrigin(origin, process.env.AGENTAI_CONTAINER_MODE === "1")) return validationFailure(503, "Nieprawidłowa konfiguracja API.");
  try {
    const upstream = await fetch(`${origin}/generation/validate`, {
      method: "POST", headers: { "Content-Type": "application/json", ...await serviceHeaders() },
      body: JSON.stringify({ worksheet }), cache: "no-store", redirect: "error", signal: AbortSignal.timeout(8000),
    });
    if (upstream.headers.get("x-agentai-service") !== "agentai-api") {
      await upstream.body?.cancel();
      return validationFailure(502, "Nieprawidłowa odpowiedź walidatora.");
    }
    if (!upstream.ok) {
      await upstream.body?.cancel();
      return validationFailure([403, 422].includes(upstream.status) ? upstream.status : 503, "Nie udało się sprawdzić szkicu.");
    }
    try {
      if (upstream.status !== 200) throw new Error("Unexpected response status");
      const report = await readMathReport(await smallJson(upstream, worksheetPayloadLimit), worksheet);
      return Response.json(report, { headers });
    } catch { return validationFailure(502, "Nieprawidłowy lub nieaktualny raport walidacji."); }
  } catch { return validationFailure(503, "Walidator niedostępny. Szkic nie został zatwierdzony."); }
}
