import { worksheetPayloadLimit } from "../worksheet-limits";
import type { MaterialCreate } from "../material-contract";
import { isAllowedApiOrigin } from "../api-origin";
import { isMaterialPage, materialId, readMaterial } from "../material-validate";
import { serviceHeaders } from "./local-request";
import { smallJson } from "./small-json";
import { failure, privateHeaders } from "./students-upstream";

export async function materialsUpstream(method: "GET" | "POST", suffix = "", body?: MaterialCreate) {
  const origin = process.env.AGENTAI_API_ORIGIN ?? "http://127.0.0.1:8000";
  if (!isAllowedApiOrigin(origin, process.env.AGENTAI_CONTAINER_MODE === "1")) return failure(503, "Brak połączenia z API.");
  const id = suffix.startsWith("/") ? suffix.slice(1) : undefined;
  if (id !== undefined && !materialId(id)) return failure(400, "Nieprawidłowy identyfikator materiału.");
  if (suffix && !id && !/^\?offset=\d+&limit=20$/.test(suffix)) return failure(400, "Nieprawidłowa strona listy.");
  try {
    const upstream = await fetch(`${origin}/materials${suffix}`, {
      method, headers: { "Content-Type": "application/json", ...await serviceHeaders() },
      body: method === "POST" ? JSON.stringify(body) : undefined,
      cache: "no-store", redirect: "error", signal: AbortSignal.timeout(10000),
    });
    if (upstream.headers.get("x-agentai-service") !== "agentai-api") return failure(502, "Odpowiedział inny serwis.");
    if (!upstream.ok) {
      await upstream.body?.cancel();
      const details: Record<number, string> = { 403: "Lokalny dostęp jest zablokowany.", 404: "Nie znaleziono materiału.",
        409: "Identyfikator zapisu jest zajęty. Sprawdź bibliotekę materiałów.", 422: "Sprawdź tytuł i format szkicu." };
      return failure(upstream.status in details ? upstream.status : 503,
        details[upstream.status] ?? "Nie potwierdzono operacji. Sprawdź Materiały lub ponów zapis bez zmiany danych.");
    }
    const data = await smallJson(upstream, worksheetPayloadLimit);
    try {
      if (method === "GET" && !id) {
        if (upstream.status !== 200 || !isMaterialPage(data)) throw Error("Invalid page");
        const query = new URLSearchParams(suffix);
        if (data.offset !== Number(query.get("offset") ?? 0) || data.limit !== 20) throw Error("Wrong page");
      } else {
        if (!(method === "POST" ? [200, 201] : [200]).includes(upstream.status)) throw Error("Wrong status");
        await readMaterial(data, body ?? id);
      }
    } catch { return failure(502, "Odpowiedź nie pasuje do materiału. Nie potwierdzono operacji."); }
    return Response.json(data, { status: upstream.status, headers: privateHeaders });
  } catch { return failure(503, "Nie potwierdzono operacji. Sprawdź Materiały lub ponów zapis bez zmiany danych."); }
}
