import { isLocalRequest } from "@/lib/server/local-request";
import { smallJson } from "@/lib/server/small-json";
import { failure, studentsUpstream } from "@/lib/server/students-upstream";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

export async function GET(request: Request) {
  if (!isLocalRequest(request)) return failure(403, "Dostęp tylko z lokalnego panelu.");
  const params = new URL(request.url).searchParams;
  if ([...params.keys()].some((key) => !["offset", "limit"].includes(key)) ||
      ["offset", "limit"].some((key) => params.getAll(key).length > 1)) {
    return failure(400, "Nieprawidłowe parametry listy.");
  }
  const offset = params.get("offset") ?? "0", limit = params.get("limit") ?? "20";
  if (!/^\d{1,7}$/.test(offset) || Number(offset) > 1000000 ||
      !/^\d{1,2}$/.test(limit) || Number(limit) < 1 || Number(limit) > 50) {
    return failure(400, "Nieprawidłowa strona listy.");
  }
  return studentsUpstream("GET", `?offset=${Number(offset)}&limit=${Number(limit)}`);
}
export async function POST(request: Request) {
  if (!isLocalRequest(request, true)) return failure(403, "Zapis tylko z lokalnego formularza JSON.");
  let data: unknown;
  try { data = await smallJson(request); }
  catch { return failure(400, "Nieprawidłowy lub zbyt duży formularz."); }
  return studentsUpstream("POST", "", data);
}
