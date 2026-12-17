import { readFile } from "node:fs/promises";
import { internetMode, publicOrigin, sessionCookie } from "./access-config";

export function isLocalRequest(request: Request, write = false): boolean {
  try {
    const host = request.headers.get("host");
    const expected = internetMode() ? publicOrigin() : `http://${host}`;
    if (internetMode() ? host !== new URL(expected).host : host !== "127.0.0.1:3000" && host !== "localhost:3000") return false;
    const site = request.headers.get("sec-fetch-site");
    if (site && site !== "same-origin" && site !== "none") return false;
    const origin = request.headers.get("origin");
    if ((write || origin !== null) && origin !== expected) return false;
    if (write && request.headers.get("content-type")?.split(";")[0].trim() !== "application/json") return false;
    return true;
  } catch { return false; }
}

export async function serviceToken(): Promise<string> {
  if (!internetMode() && process.env.AGENTAI_LOCAL_TUTOR_MODE !== "1") throw new Error("Local mode disabled");
  const path = process.env.AGENTAI_INTERNAL_TOKEN_FILE;
  if (!path) throw new Error("Missing token file");
  const token = (await readFile(path, "utf8")).trim();
  if (!/^[a-f0-9]{64}$/.test(token)) throw new Error("Invalid token");
  return token;
}

export async function serviceHeaders(explicitToken?: string): Promise<Record<string, string>> {
  const headers: Record<string, string> = { "X-AgentAI-Internal": await serviceToken() };
  if (internetMode()) {
    // Never trust client-supplied owner/role or forward arbitrary cookies.
    const token = explicitToken ?? (await (await import("next/headers")).cookies()).get(sessionCookie)?.value ?? "";
    if (token && !/^[a-f0-9]{64}$/.test(token)) throw new Error("Invalid session token");
    if (token) headers.Cookie = `${sessionCookie}=${token}`;
    headers.Origin = publicOrigin();
  }
  return headers;
}
