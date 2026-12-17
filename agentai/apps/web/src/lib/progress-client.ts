import type { StudentProgress } from "./progress-contract";
import { materialId } from "./material-validate";
import { isProgress } from "./progress-validate";
import { smallJson } from "./server/small-json";
export async function fetchProgress(id: string, signal: AbortSignal): Promise<StudentProgress> {
  if (!materialId(id)) throw new Error("Nieprawidłowy identyfikator ucznia.");
  let response: Response;
  try { response = await fetch(`/api/students/${id}/progress`, { cache: "no-store", signal }); }
  catch { throw new Error("Nie udało się połączyć z panelem lub upłynął czas odczytu. Użyj przycisku Odśwież."); }
  if (!response.ok) { await response.body?.cancel(); throw new Error(response.status === 404 ? "Nie znaleziono ucznia." : "Nie udało się odczytać wyników. Użyj przycisku Odśwież."); }
  let data: unknown;
  try { data = await smallJson(response, 2000000); }
  catch { throw new Error("Nie udało się odczytać kompletnego raportu ucznia."); }
  if (!isProgress(data) || data.student.id !== id) throw new Error("Raport nie odpowiada wybranemu uczniowi.");
  return data;
}
