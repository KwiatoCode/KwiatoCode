import { isAssessmentCreate } from "@/lib/assessment-input";
import { materialId } from "@/lib/material-validate";
import { assessmentUpstream } from "@/lib/server/assessment-upstream";
import { isLocalRequest } from "@/lib/server/local-request";
import { smallJson } from "@/lib/server/small-json";
import { failure } from "@/lib/server/students-upstream";
export const dynamic = "force-dynamic";
export const runtime = "nodejs";

export async function GET(request: Request) {
  if (!isLocalRequest(request)) return failure(403, "Dostęp tylko z lokalnego panelu.");
  const p = new URL(request.url).searchParams;
  if ([...p.keys()].some((k) => !["material_id", "student_id", "offset"].includes(k) || p.getAll(k).length !== 1)) return failure(400, "Nieprawidłowe parametry.");
  const id = p.get("material_id"), student = p.get("student_id"), offset = p.get("offset") ?? "0";
  if (!materialId(id) || student !== null && !materialId(student) || !/^\d{1,7}$/.test(offset) || Number(offset) > 1000000) return failure(422, "Nieprawidłowy identyfikator lub strona.");
  return assessmentUpstream("GET", `?material_id=${id}&offset=${Number(offset)}${student ? `&student_id=${student}` : ""}`);
}
export async function POST(request: Request) {
  if (!isLocalRequest(request, true)) return failure(403, "Dostęp tylko z lokalnego panelu.");
  if (new URL(request.url).search) return failure(400, "Parametry przekaż w JSON.");
  let data: unknown;
  try { data = await smallJson(request, 64000); } catch { return failure(400, "Nieprawidłowe lub zbyt duże dane."); }
  if (!isAssessmentCreate(data)) return failure(422, "Sprawdź odpowiedzi, czasy i zgodę na zapis.");
  return assessmentUpstream("POST", "", data);
}
