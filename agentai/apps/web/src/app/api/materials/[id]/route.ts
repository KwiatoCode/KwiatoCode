import { materialId } from "@/lib/material-validate";
import { isLocalRequest } from "@/lib/server/local-request";
import { materialsUpstream } from "@/lib/server/materials-upstream";
import { failure } from "@/lib/server/students-upstream";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";
export async function GET(request: Request, context: { params: Promise<{ id: string }> }) {
  if (!isLocalRequest(request)) return failure(403, "Dostęp tylko z lokalnego panelu.");
  if (new URL(request.url).search) return failure(400, "Nieprawidłowe parametry.");
  const { id } = await context.params;
  if (!materialId(id)) return failure(404, "Nie znaleziono materiału.");
  return materialsUpstream("GET", `/${id}`);
}
