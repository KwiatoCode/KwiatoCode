import type { MaterialRead } from "./material-contract";
import { approvalHash } from "./approval-validate";
import { materialId, readMaterial } from "./material-validate";

export async function approveMaterial(material: MaterialRead, confirmed: boolean) {
  if (confirmed !== true || !materialId(material.id) || material.validation_status !== "VERIFIED") {
    throw new Error("Sprawdź raport i zaznacz potwierdzenie przeglądu.");
  }
  const expected_hash = await approvalHash(material);
  let response: Response;
  try { response = await fetch(`/api/materials/${material.id}/approve`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ confirmed: true, expected_hash }), cache: "no-store",
    redirect: "error", signal: AbortSignal.timeout(15000),
  }); } catch { throw new Error("Brak potwierdzenia. Odśwież status z bazy lub ponów bez zmiany materiału."); }
  if (!response.ok) {
    const messages: Record<number, string> = { 409: "Nie można zatwierdzić tej wersji. Odśwież status i sprawdź raport.",
      403: "Dostęp zablokowany.", 404: "Nie znaleziono materiału.", 422: "Potwierdź przegląd aktualnego materiału." };
    throw new Error(messages[response.status] ?? "Brak potwierdzenia. Odśwież status z bazy lub ponów próbę.");
  }
  const result = await readMaterial(await response.json(), material.id);
  if (response.status !== 200 || result.status !== "READY" || await approvalHash(result) !== expected_hash) {
    throw new Error("Odpowiedź nie potwierdza zatwierdzenia tej treści. Odśwież status z bazy.");
  }
  return result;
}
