import type { AssessmentCreate } from "../assessment-contract";
import { isAssessment, isAssessmentPage } from "../assessment-validate";
import { isAllowedApiOrigin } from "../api-origin";
import { serviceHeaders } from "./local-request";
import { smallJson } from "./small-json";
import { failure, privateHeaders } from "./students-upstream";

export async function assessmentUpstream(method: "GET" | "POST", query: string, body?: AssessmentCreate) {
  const origin = process.env.AGENTAI_API_ORIGIN ?? "http://127.0.0.1:8000";
  if (!isAllowedApiOrigin(origin, process.env.AGENTAI_CONTAINER_MODE === "1")) return failure(503, "Brak lokalnego API.");
  try {
    const response = await fetch(`${origin}/assessments${query}`, { method, cache: "no-store", redirect: "error",
      headers: { "Content-Type": "application/json", ...await serviceHeaders() },
      signal: AbortSignal.timeout(12000), body: body ? JSON.stringify(body) : undefined });
    if (response.headers.get("x-agentai-service") !== "agentai-api") { await response.body?.cancel(); return failure(502, "Odpowiedział inny serwis."); }
    if (!response.ok) {
      await response.body?.cancel();
      const messages: Record<number, string> = { 403: "Dostęp zablokowany.", 404: "Nie znaleziono ucznia, materiału lub oceny.",
        409: "Wymagany aktualny zatwierdzony materiał. ID może dotyczyć innej próby — sprawdź historię.",
        422: "Sprawdź pola i kolejność odpowiedzi." };
      return failure(response.status in messages ? response.status : 503, messages[response.status] ?? "Zapis lub odczyt niepotwierdzony. Sprawdź historię.");
    }
    const data = await smallJson(response, 3 * 1024 * 1024);
    if (method === "POST") {
      if (!body || ![200, 201].includes(response.status) || !isAssessment(data) || data.id !== body.request_id ||
          data.material_id !== body.material_id || data.student_id !== body.student_id || data.report.items.length !== body.answers.length ||
          data.report.items.some((a, i) => a.question_id !== body.answers[i].question_id || a.answer !== body.answers[i].answer.trim() ||
            a.assistance !== body.answers[i].assistance || a.seconds !== body.answers[i].seconds || a.error_kind !== body.answers[i].error_kind)) return failure(502, "Potwierdzenie nie dotyczy tego zapisu.");
    } else {
      const params = new URLSearchParams(query);
      if (response.status !== 200 || !isAssessmentPage(data) || data.offset !== Number(params.get("offset") ?? 0) ||
          data.items.some((row) => row.material_id !== params.get("material_id") || params.has("student_id") && row.student_id !== params.get("student_id"))) return failure(502, "Nieprawidłowa historia ocen.");
    }
    return Response.json(data, { status: response.status, headers: privateHeaders });
  } catch { return failure(503, "Brak potwierdzenia. Ponów ten sam zapis lub sprawdź historię, nie twórz od razu nowej próby."); }
}
