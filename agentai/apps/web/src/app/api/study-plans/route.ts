import { isPlanCreate } from "@/lib/study-plan-validate";
import { materialId } from "@/lib/material-validate";
import { studyPlanUpstream } from "@/lib/server/study-plan-upstream";
import { isLocalRequest } from "@/lib/server/local-request";
import { smallJson } from "@/lib/server/small-json";
import { failure } from "@/lib/server/students-upstream";
export const dynamic = "force-dynamic";
export const runtime = "nodejs";

export async function GET(request: Request) {
  if (!isLocalRequest(request)) return failure(403, "Dostęp tylko z lokalnego panelu.");
  const p = new URL(request.url).searchParams, student = p.get("student_id"), offset = p.get("offset") ?? "0";
  if ([...p.keys()].some((k) => !["student_id", "offset"].includes(k) || p.getAll(k).length !== 1)) return failure(400, "Nieprawidłowe parametry.");
  if (!materialId(student) || !/^\d{1,7}$/.test(offset) || Number(offset) > 1000000) return failure(422, "Nieprawidłowy uczeń lub strona.");
  return studyPlanUpstream("GET", `?student_id=${student}&offset=${Number(offset)}`);
}
export async function POST(request: Request) {
  if (!isLocalRequest(request, true)) return failure(403, "Dostęp tylko z lokalnego panelu.");
  if (new URL(request.url).search) return failure(400, "Parametry przekaż w JSON.");
  let data: unknown;
  try { data = await smallJson(request, 3000); } catch { return failure(400, "Nieprawidłowe lub zbyt duże dane."); }
  if (!isPlanCreate(data)) return failure(422, "Sprawdź datę, tygodnie, czas i potwierdzenie.");
  return studyPlanUpstream("POST", "", data);
}
