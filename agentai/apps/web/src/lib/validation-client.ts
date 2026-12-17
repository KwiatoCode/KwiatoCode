import { worksheetPayloadLimit } from "./worksheet-limits";
import type { Worksheet } from "./generator-contract";
import type { MathReport } from "./validation-contract";
import { readMathReport } from "./validation-validate";
import { smallJson } from "./server/small-json";

export async function requestValidation(worksheet: Worksheet): Promise<MathReport> {
  const response = await fetch("/api/generation/validate", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ worksheet }),
    cache: "no-store", signal: AbortSignal.timeout(12000),
  });
  if (!response.ok) {
    await response.body?.cancel();
    throw new Error("Walidator nie odpowiedział poprawnie. Nie uznaję szkicu za sprawdzony. Spróbuj ponownie.");
  }
  return readMathReport(await smallJson(response, worksheetPayloadLimit), worksheet);
}
