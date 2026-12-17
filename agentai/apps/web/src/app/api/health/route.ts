import { isAllowedApiOrigin } from "@/lib/api-origin";
import { isHealthResponse } from "@/lib/health";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";
const headers = { "Cache-Control": "no-store" };

export async function GET() {
  const origin = process.env.AGENTAI_API_ORIGIN ?? "http://127.0.0.1:8000";
  // Tylko loopback lub dokladna nazwa uslugi Compose; nigdy adres z requestu.
  if (!isAllowedApiOrigin(origin, process.env.AGENTAI_CONTAINER_MODE === "1")) {
    return Response.json({ status: "configuration_error" }, { status: 503, headers });
  }
  try {
    const upstream = await fetch(`${origin}/health`, {
      cache: "no-store", redirect: "error", signal: AbortSignal.timeout(2500),
    });
    const data: unknown = await upstream.json();
    if (!upstream.ok || upstream.headers.get("x-agentai-service") !== "agentai-api" ||
        !isHealthResponse(data)) {
      return Response.json({ status: "invalid_response" }, { status: 502, headers });
    }
    return Response.json(data, { headers });
  } catch {
    return Response.json({ status: "unavailable" }, { status: 503, headers });
  }
}
