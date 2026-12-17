import { isLocalRequest, serviceHeaders } from "@/lib/server/local-request";
import { isAllowedApiOrigin } from "@/lib/api-origin";
import { smallJson } from "@/lib/server/small-json";
import { authHeaders } from "@/lib/server/auth-upstream";
export const dynamic = "force-dynamic";
export async function GET(request: Request) {
  const failure = (status: number) => Response.json({ detail: "Nie potwierdzono odczytu własnego profilu." }, { status, headers: authHeaders });
  if (!isLocalRequest(request)) return failure(403);
  if (new URL(request.url).search) return failure(400);
  try {
    const origin = process.env.AGENTAI_API_ORIGIN ?? "http://127.0.0.1:8000";
    if (!isAllowedApiOrigin(origin, process.env.AGENTAI_CONTAINER_MODE === "1")) return failure(503);
    const upstream = await fetch(`${origin}/learner/home`, { headers: await serviceHeaders(), cache: "no-store", redirect: "error", signal: AbortSignal.timeout(8000) });
    if (upstream.headers.get("x-agentai-service") !== "agentai-api") return failure(502);
    if (!upstream.ok) return failure([401, 403, 404].includes(upstream.status) ? upstream.status : 503);
    const data = await smallJson(upstream, 2048);
    if (!data || typeof data !== "object" || Array.isArray(data)) return failure(502);
    const v = data as Record<string, unknown>;
    if (Object.keys(v).length !== 4 || typeof v.pseudonym !== "string" || v.pseudonym.length > 80 ||
        !Number.isInteger(v.exam_year) || !Number.isInteger(v.target_percent) || v.tutor_status !== "LEARNING_AVAILABLE") return failure(502);
    return Response.json(v, { headers: authHeaders });
  } catch { return failure(503); }
}
