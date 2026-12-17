import { isAllowedApiOrigin } from "../api-origin";
import { isStudent, isStudentPage } from "../students-validate";
import { serviceHeaders } from "./local-request";
import { smallJson } from "./small-json";

export const privateHeaders = { "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" };
export function failure(status: number, detail: string) {
  return Response.json({ detail }, { status, headers: privateHeaders });
}
export async function studentsUpstream(method: "GET" | "POST", query = "", body?: unknown) {
  const origin = process.env.AGENTAI_API_ORIGIN ?? "http://127.0.0.1:8000";
  if (!isAllowedApiOrigin(origin, process.env.AGENTAI_CONTAINER_MODE === "1")) {
    return failure(503, "Nieprawidłowa konfiguracja połączenia z API.");
  }
  try {
    const authHeaders = await serviceHeaders();
    const upstream = await fetch(`${origin}/students${query}`, {
      method, headers: { "Content-Type": "application/json", ...authHeaders },
      body: method === "POST" ? JSON.stringify(body) : undefined,
      cache: "no-store", redirect: "error", signal: AbortSignal.timeout(8000),
    });
    if (upstream.headers.get("x-agentai-service") !== "agentai-api") {
      return failure(502, "Nieprawidłowa odpowiedź API.");
    }
    const data = await smallJson(upstream, 64000);
    if (!upstream.ok) {
      const details: Record<number, string> = {
        403: "Lokalny dostęp do uczniów jest zablokowany.",
        409: "Identyfikator zapisu jest zajęty. Odśwież formularz.",
        422: "Sprawdź pseudonim i zakresy liczb w formularzu.",
      };
      return failure(upstream.status in details ? upstream.status : 503,
        details[upstream.status] ?? "Baza danych jest chwilowo niedostępna.");
    }
    if ((method === "GET" && (upstream.status !== 200 || !isStudentPage(data))) ||
        (method === "POST" && (![200, 201].includes(upstream.status) || !isStudent(data)))) {
      return failure(502, "Odpowiedź API nie pasuje do kontraktu ucznia.");
    }
    return Response.json(data, { status: upstream.status, headers: privateHeaders });
  } catch { return failure(503, "Nie otrzymano potwierdzenia z API. Sprawdź listę lub ponów zapis bez zmiany danych."); }
}
