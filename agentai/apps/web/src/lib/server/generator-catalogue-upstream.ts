import { isAllowedApiOrigin } from "../api-origin";
import { isGeneratorCatalogue, isExamCatalogue } from "../generator-catalogue";
import { serviceHeaders } from "./local-request";
import { smallJson } from "./small-json";
import { generatorFailure } from "./generator-upstream";

export async function catalogueUpstream(exam = false): Promise<Response> {
  const origin = process.env.AGENTAI_API_ORIGIN ?? "http://127.0.0.1:8000";
  if (!isAllowedApiOrigin(origin, process.env.AGENTAI_CONTAINER_MODE === "1")) return generatorFailure(503, "Brak połączenia z API.");
  try {
    const response = await fetch(`${origin}/generation/${exam ? "exam-catalogue" : "catalogue"}`, { headers: await serviceHeaders(), cache: "no-store",
      redirect: "error", signal: AbortSignal.timeout(8000) });
    if (response.headers.get("x-agentai-service") !== "agentai-api" || response.status !== 200) {
      await response.body?.cancel();
      return generatorFailure([401, 403].includes(response.status) ? response.status : 503, "Katalog tematów jest niedostępny.");
    }
    const result = await smallJson(response, 64000);
    if (!(exam ? isExamCatalogue(result) : isGeneratorCatalogue(result))) return generatorFailure(502, "Nieprawidłowy katalog tematów.");
    return Response.json(result, { headers: { "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" } });
  } catch { return generatorFailure(503, "Nie udało się pobrać katalogu tematów."); }
}
