import type { CallView } from "./ai-live-contract";
import type { MaterialRead } from "./material-contract";
import { readMaterial } from "./material-validate";

export function canImport(call: CallView): boolean {
  return call.state === "COMPLETE" && call.error_code === null && call.result?.math_status === "VERIFIED";
}
export async function readImported(value: unknown, callId: string): Promise<MaterialRead> {
  const material = await readMaterial(value);
  const worksheet = material.content.worksheet;
  if (worksheet.provider !== "ai-import" || worksheet.questions.length !== 1 ||
      worksheet.questions[0].source_refs[0] !== `ai-call:${callId}` || material.validation_status !== "VERIFIED") {
    throw new Error("Potwierdzenie importu dotyczy innej próby albo niepoprawnego materiału.");
  }
  return material;
}
export async function importMaterial(callId: string): Promise<MaterialRead> {
  const response = await fetch(`/api/ai/live/trials/${callId}/material`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ confirmed: true }), cache: "no-store", signal: AbortSignal.timeout(15000),
  });
  if (!response.ok) {
    const messages: Record<number, string> = { 404: "Nie znaleziono próby w Twoim rejestrze.",
      409: "Import zablokowany: brak spójnego, poprawnego wyniku albo konflikt zapisu." };
    throw new Error(messages[response.status] ?? "Nie potwierdzono importu. Ponów import tej samej próby; nie uruchamiaj modelu.");
  }
  if (![200, 201].includes(response.status)) throw new Error("Nie potwierdzono zapisu.");
  return readImported(await response.json(), callId);
}
