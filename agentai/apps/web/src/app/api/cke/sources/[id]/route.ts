import { sourceId } from "@/lib/cke-validate";
import { ckeUpstream } from "@/lib/server/cke-upstream";
import { isLocalRequest } from "@/lib/server/local-request";
import { failure } from "@/lib/server/students-upstream";
export const dynamic = "force-dynamic";
export const runtime = "nodejs";
export async function GET(request: Request, context: { params: Promise<{ id: string }> }) {
  if (!isLocalRequest(request)) return failure(403, "Dostęp tylko z lokalnego panelu.");
  const { id } = await context.params;
  if (!sourceId(id)) return failure(404, "Nie znaleziono źródła.");
  if (new URL(request.url).search) return failure(400, "Historia nie przyjmuje parametrów.");
  return ckeUpstream(null, id);
}
