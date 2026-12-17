import { worksheetPayloadLimit } from "@/lib/worksheet-limits";
import { isMaterialCreate } from "@/lib/material-validate";
import { isLocalRequest } from "@/lib/server/local-request";
import { materialsUpstream } from "@/lib/server/materials-upstream";
import { smallJson } from "@/lib/server/small-json";
import { failure } from "@/lib/server/students-upstream";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";
export async function GET(request: Request) {
  if (!isLocalRequest(request)) return failure(403, "Dostęp tylko z lokalnego panelu.");
  const query = new URL(request.url).searchParams;
  if ([...query.keys()].some((key) => key !== "offset") || query.getAll("offset").length > 1) return failure(400, "Nieprawidłowe parametry listy.");
  const offset = query.get("offset") ?? "0";
  if (!/^\d{1,7}$/.test(offset) || Number(offset) > 1000000) return failure(422, "Nieprawidłowa strona listy.");
  return materialsUpstream("GET", `?offset=${Number(offset)}&limit=20`);
}
export async function POST(request: Request) {
  if (!isLocalRequest(request, true)) return failure(403, "Dostęp tylko z lokalnego panelu.");
  if (new URL(request.url).search) return failure(400, "Parametry przekaż w JSON.");
  let data: unknown;
  try { data = await smallJson(request, worksheetPayloadLimit); }
  catch { return failure(400, "Nieprawidłowy lub zbyt duży szkic."); }
  if (!isMaterialCreate(data)) return failure(422, "Sprawdź tytuł i format szkicu.");
  return materialsUpstream("POST", "", data);
}
