import { aiFailure, aiUpstream } from "@/lib/server/ai-upstream";
import { isLocalRequest } from "@/lib/server/local-request";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

export async function GET(request: Request) {
  if (!isLocalRequest(request)) return aiFailure(403, "Dostęp wyłącznie z lokalnego panelu.");
  if (new URL(request.url).search) return aiFailure(400, "Ten odczyt nie przyjmuje parametrów.");
  return aiUpstream();
}
