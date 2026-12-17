import { parseSourceFilters } from "@/lib/cke-validate";
import { ckeUpstream } from "@/lib/server/cke-upstream";
import { isLocalRequest } from "@/lib/server/local-request";
import { failure } from "@/lib/server/students-upstream";
export const dynamic = "force-dynamic";
export const runtime = "nodejs";
export async function GET(request: Request) {
  if (!isLocalRequest(request)) return failure(403, "Dostęp tylko z lokalnego panelu.");
  const filters = parseSourceFilters(new URL(request.url).searchParams);
  if (!filters) return failure(422, "Sprawdź tekst, rodzaj dokumentu i rok.");
  return ckeUpstream(filters);
}
