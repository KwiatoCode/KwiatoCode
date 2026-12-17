import { isApprovalRequest } from "@/lib/approval-validate";
import { materialId } from "@/lib/material-validate";
import { isLocalRequest } from "@/lib/server/local-request";
import { approvalUpstream } from "@/lib/server/approval-upstream";
import { smallJson } from "@/lib/server/small-json";
import { failure } from "@/lib/server/students-upstream";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";
export async function POST(request: Request, context: { params: Promise<{ id: string }> }) {
  if (!isLocalRequest(request, true)) return failure(403, "Dostęp tylko z lokalnego panelu.");
  if (new URL(request.url).search) return failure(400, "Nieprawidłowe parametry.");
  const { id } = await context.params;
  if (!materialId(id)) return failure(404, "Nie znaleziono materiału.");
  let data: unknown;
  try { data = await smallJson(request, 1024); }
  catch { return failure(400, "Nieprawidłowe potwierdzenie."); }
  if (!isApprovalRequest(data)) return failure(422, "Wymagane potwierdzenie przeglądu i zgodny skrót treści.");
  return approvalUpstream(id, data);
}
