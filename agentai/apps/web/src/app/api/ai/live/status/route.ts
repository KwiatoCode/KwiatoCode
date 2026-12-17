import { isLocalRequest } from "@/lib/server/local-request";
import { liveFailure, liveUpstream } from "@/lib/server/ai-live-upstream";
export const dynamic = "force-dynamic";
export async function GET(request: Request) {
  if (!isLocalRequest(request)) return liveFailure(403, "Brak dostępu.");
  if (new URL(request.url).search) return liveFailure(400, "Nie przyjmujemy parametrów.");
  return liveUpstream("status");
}
