import { materialId } from "@/lib/material-validate";
import { isLocalRequest } from "@/lib/server/local-request";
import { failure } from "@/lib/server/students-upstream";
import { progressUpstream } from "@/lib/server/progress-upstream";
export const runtime = "nodejs";
export const dynamic = "force-dynamic";
export async function GET(request: Request, { params }: { params: Promise<{ id: string }> }) {
  if (!isLocalRequest(request)) return failure(403, "Dostęp tylko z lokalnego panelu.");
  if (new URL(request.url).search) return failure(400, "Ten widok nie przyjmuje dodatkowych parametrów.");
  const { id } = await params;
  if (!materialId(id)) return failure(404, "Nie znaleziono ucznia.");
  return progressUpstream(id);
}
