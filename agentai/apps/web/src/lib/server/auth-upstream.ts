import { isAllowedApiOrigin } from "../api-origin";
import { internetMode, sessionCookie } from "./access-config";
import { serviceHeaders } from "./local-request";
import { smallJson } from "./small-json";
export type Identity = { role: "TEACHER" | "STUDENT"; must_change_password: boolean };
export const authHeaders = { "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" };
export function isIdentity(value: unknown): value is Identity {
  if (!value || typeof value !== "object" || Array.isArray(value)) return false;
  const v = value as Record<string, unknown>;
  return Object.keys(v).length === 2 && ["TEACHER", "STUDENT"].includes(String(v.role)) && typeof v.must_change_password === "boolean";
}
export async function authUpstream(operation: "login" | "logout" | "me" | "password", body?: unknown, token?: string): Promise<Response> {
  try {
    if (!internetMode()) return Response.json({ detail: "Logowanie internetowe jest wyłączone." }, { status: 404, headers: authHeaders });
    const origin = process.env.AGENTAI_API_ORIGIN ?? "http://127.0.0.1:8000";
    if (!isAllowedApiOrigin(origin, process.env.AGENTAI_CONTAINER_MODE === "1")) throw new Error("Invalid API origin");
    const upstream = await fetch(`${origin}/auth/${operation}`, {
      method: operation === "me" ? "GET" : "POST", headers: { ...await serviceHeaders(token), "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body), cache: "no-store", redirect: "error", signal: AbortSignal.timeout(15000),
    });
    if (upstream.headers.get("x-agentai-service") !== "agentai-api") throw new Error("Unknown service");
    if (!upstream.ok) {
      await upstream.body?.cancel();
      const code = [400, 401, 403, 404, 422, 429].includes(upstream.status) ? upstream.status : 503;
      return Response.json({ detail: code === 429 ? "Zbyt wiele prób. Spróbuj później." :
        code === 401 ? "Nieprawidłowy login, hasło lub wygasła sesja." : "Nie potwierdzono operacji konta." }, { status: code, headers: authHeaders });
    }
    const headers = new Headers(authHeaders);
    const cookie = upstream.headers.get("set-cookie");
    if (cookie) {
      if (!cookie.startsWith(`${sessionCookie}=`) || !/;\s*Secure/i.test(cookie) || !/;\s*HttpOnly/i.test(cookie) || /;\s*Domain=/i.test(cookie) || !/;\s*SameSite=Strict/i.test(cookie)) throw new Error("Invalid session cookie");
      headers.set("Set-Cookie", cookie);
    }
    if (operation === "logout" || operation === "password") {
      if (upstream.status !== 204) throw new Error("Invalid status");
      return new Response(null, { status: 204, headers });
    }
    const data = await smallJson(upstream, 2048);
    if (upstream.status !== 200 || !isIdentity(data) || (operation === "login" && !cookie)) throw new Error("Invalid identity");
    return Response.json(data, { headers });
  } catch {
    return Response.json({ detail: "Logowanie jest chwilowo niedostępne." }, { status: 503, headers: authHeaders });
  }
}
