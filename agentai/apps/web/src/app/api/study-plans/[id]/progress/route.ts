import { materialId } from "@/lib/material-validate";
import { isSessionChange } from "@/lib/plan-progress-validate";
import { planProgressUpstream } from "@/lib/server/plan-progress-upstream";
import { isLocalRequest } from "@/lib/server/local-request";
import { smallJson } from "@/lib/server/small-json";
import { failure } from "@/lib/server/students-upstream";
export const dynamic = "force-dynamic";
export const runtime = "nodejs";
type Context = { params: Promise<{ id: string }> };
export async function GET(request: Request, { params }: Context) {
  if (!isLocalRequest(request)) return failure(403, "Dostęp tylko z lokalnego panelu.");
  if (new URL(request.url).search) return failure(400, "Nieprawidłowe parametry.");
  const { id } = await params;
  if (!materialId(id)) return failure(404, "Nie znaleziono planu.");
  return planProgressUpstream("GET", id);
}
export async function POST(request: Request, { params }: Context) {
  if (!isLocalRequest(request, true)) return failure(403, "Dostęp tylko z lokalnego panelu.");
  if (new URL(request.url).search) return failure(400, "Parametry przekaż w JSON.");
  const { id } = await params;
  if (!materialId(id)) return failure(404, "Nie znaleziono planu.");
  let data: unknown;
  try { data = await smallJson(request, 2000); } catch { return failure(400, "Nieprawidłowe lub zbyt duże dane."); }
  if (!isSessionChange(data)) return failure(422, "Sprawdź sesję, status i potwierdzenie.");
  return planProgressUpstream("POST", id, data);
}
