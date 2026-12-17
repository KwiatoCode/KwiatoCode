import { worksheetPayloadLimit } from "./worksheet-limits";
import type { GenerationParameters, Worksheet } from "./generator-contract";
import { isWorksheet } from "./generator-validate";
import { smallJson } from "./server/small-json";

export async function requestPreview(parameters: GenerationParameters): Promise<Worksheet> {
  const response = await fetch("/api/generation/preview", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(parameters),
    cache: "no-store", signal: AbortSignal.timeout(12000),
  });
  if (!response.ok) {
    await response.body?.cancel();
    throw new Error(response.status === 422 ? "Sprawdź wartości formularza." : "Generator nie odpowiedział poprawnie. Sprawdź API i spróbuj ponownie.");
  }
  const data = await smallJson(response, worksheetPayloadLimit);
  if (!isWorksheet(data, parameters)) throw new Error("Otrzymano nieprawidłowy szkic. Nie wyświetlam go jako poprawnego wyniku.");
  return data;
}
