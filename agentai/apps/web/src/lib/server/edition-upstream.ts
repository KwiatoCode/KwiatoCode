import { worksheetPayloadLimit } from "../worksheet-limits";
import { isAllowedApiOrigin } from "../api-origin";
import { materialId } from "../material-validate";
import { readEdition, type Audience } from "../edition-validate";
import { serviceHeaders } from "./local-request";
import { smallJson } from "./small-json";
import { failure, privateHeaders } from "./students-upstream";

export async function editionUpstream(id: string, audience: Audience) {
  const origin = process.env.AGENTAI_API_ORIGIN ?? "http://127.0.0.1:8000";
  if (!isAllowedApiOrigin(origin, process.env.AGENTAI_CONTAINER_MODE === "1") || !materialId(id)) return failure(503, "Brak połączenia z API.");
  try {
    // Never fetch the full /materials/{id} record for a student's document.
    const upstream = await fetch(`${origin}/materials/${id}/editions/${audience}`, {
      headers: { ...await serviceHeaders() }, cache: "no-store",
      redirect: "error", signal: AbortSignal.timeout(10000),
    });
    if (upstream.headers.get("x-agentai-service") !== "agentai-api") {
      await upstream.body?.cancel(); return failure(502, "Odpowiedział inny serwis.");
    }
    if (upstream.status !== 200) {
      await upstream.body?.cancel();
      const messages: Record<number, string> = { 403: "Dostęp zablokowany.", 404: "Nie znaleziono materiału.",
        409: "Najpierw zatwierdź zapisany materiał." };
      return failure(upstream.status in messages ? upstream.status : 503,
        messages[upstream.status] ?? "Nie udało się odczytać wersji materiału.");
    }
    try {
      const edition = readEdition(await smallJson(upstream, worksheetPayloadLimit), id, audience);
      return Response.json(edition, { headers: privateHeaders });
    } catch { return failure(502, "Nieprawidłowy format wersji. Dokument nie został udostępniony."); }
  } catch { return failure(503, "API nie odpowiada. Nie utworzono dokumentu zastępczego."); }
}
