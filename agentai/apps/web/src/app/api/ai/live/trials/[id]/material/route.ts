import { hasKeys } from "@/lib/contract-values";
import { materialId } from "@/lib/material-validate";
import { importUpstream } from "@/lib/server/ai-material-upstream";
import { isLocalRequest } from "@/lib/server/local-request";
import { smallJson } from "@/lib/server/small-json";
import { failure } from "@/lib/server/students-upstream";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";
export async function POST(request: Request, context: { params: Promise<{ id: string }> }) {
  if (!isLocalRequest(request, true)) return failure(403, "Dostęp tylko z lokalnego panelu.");
  if (new URL(request.url).search) return failure(400, "Import nie przyjmuje parametrów adresu.");
  const { id } = await context.params;
  if (!materialId(id)) return failure(404, "Nie znaleziono próby.");
  let data: unknown;
  try { data = await smallJson(request, 512); }
  catch { return failure(400, "Nieprawidłowe potwierdzenie importu."); }
  if (!hasKeys(data, ["confirmed"]) || data.confirmed !== true) return failure(422, "Potwierdź zapis szkicu.");
  return importUpstream(id);
}
