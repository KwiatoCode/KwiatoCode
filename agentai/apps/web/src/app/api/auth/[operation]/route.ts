import { authHeaders, authUpstream } from "@/lib/server/auth-upstream";
import { isLocalRequest } from "@/lib/server/local-request";
import { smallJson } from "@/lib/server/small-json";
export const dynamic = "force-dynamic";
function denied(status: number) { return Response.json({ detail: "Nieprawidłowe żądanie konta." }, { status, headers: authHeaders }); }
export async function GET(request: Request, { params }: { params: Promise<{ operation: string }> }) {
  if (!isLocalRequest(request)) return denied(403);
  if (new URL(request.url).search) return denied(400);
  if ((await params).operation !== "me") return denied(404);
  return authUpstream("me");
}
export async function POST(request: Request, { params }: { params: Promise<{ operation: string }> }) {
  if (!isLocalRequest(request, true)) return denied(403);
  if (new URL(request.url).search) return denied(400);
  const operation = (await params).operation;
  if (!["login", "logout", "password"].includes(operation)) return denied(404);
  try {
    const data: unknown = await smallJson(request, 4096);
    if (!data || typeof data !== "object" || Array.isArray(data)) return denied(422);
    const body = data as Record<string, unknown>;
    const expected = operation === "login" ? ["username", "password"] : operation === "password" ? ["current_password", "new_password"] : [];
    if (Object.keys(body).length !== expected.length || expected.some(k => typeof body[k] !== "string" || (body[k] as string).length > 128)) return denied(422);
    return authUpstream(operation as "login" | "logout" | "password", body);
  } catch { return denied(422); }
}
