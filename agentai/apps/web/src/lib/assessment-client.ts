import type { AssessmentCreate, AssessmentPage, AssessmentRead } from "./assessment-contract";
import { isAssessmentCreate } from "./assessment-input";
import { isAssessment, isAssessmentPage } from "./assessment-validate";
import { materialId } from "./material-validate";

async function call(path: string, init: RequestInit): Promise<unknown> {
  let response: Response;
  try { response = await fetch(path, { ...init, cache: "no-store", redirect: "error", signal: init.signal ?? AbortSignal.timeout(16000) }); }
  catch { throw new Error("Brak potwierdzenia zapisu. Ponów bez zmiany odpowiedzi lub sprawdź historię."); }
  if (!response.ok) {
    const details: Record<number, string> = { 409: "Wymagany aktualny zatwierdzony materiał; ID może dotyczyć innej próby. Sprawdź historię.",
      404: "Nie znaleziono profilu lub materiału.", 422: "Sprawdź odpowiedzi i zgodę.", 403: "Dostęp zablokowany." };
    throw new Error(details[response.status] ?? "Operacja niepotwierdzona. Sprawdź historię i ponów tę samą próbę.");
  }
  return response.json() as Promise<unknown>;
}
export async function saveAssessment(data: AssessmentCreate): Promise<AssessmentRead> {
  if (!isAssessmentCreate(data)) throw new Error("Sprawdź formularz.");
  const result = await call("/api/assessments", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
  if (!isAssessment(result) || result.id !== data.request_id || result.student_id !== data.student_id || result.material_id !== data.material_id) throw new Error("Otrzymano potwierdzenie innego zapisu.");
  return result;
}
export async function fetchAssessments(id: string, offset: number, signal: AbortSignal): Promise<AssessmentPage> {
  if (!materialId(id)) throw new Error("Nieprawidłowy materiał.");
  const result = await call(`/api/assessments?material_id=${id}&offset=${offset}`, { signal });
  if (!isAssessmentPage(result) || result.offset !== offset || result.items.some((r) => r.material_id !== id)) throw new Error("Nieprawidłowa historia odpowiedzi.");
  return result;
}
