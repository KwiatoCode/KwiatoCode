import { isGenerationParameters } from "@/lib/generator-validate";
import { generatorFailure, generatorUpstream } from "@/lib/server/generator-upstream";
import { isLocalRequest } from "@/lib/server/local-request";
import { smallJson } from "@/lib/server/small-json";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

export async function POST(request: Request) {
  if (!isLocalRequest(request, true)) return generatorFailure(403, "Dostęp tylko z lokalnego formularza JSON.");
  if (new URL(request.url).search) return generatorFailure(400, "Parametry przekaż w formularzu.");
  let data: unknown;
  try { data = await smallJson(request, 4096); }
  catch { return generatorFailure(400, "Nieprawidłowy lub zbyt duży formularz."); }
  if (!isGenerationParameters(data)) return generatorFailure(422, "Sprawdź temat, poziom, liczbę zadań, czas i numer zestawu.");
  return generatorUpstream(data);
}
