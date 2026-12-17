import { worksheetPayloadLimit } from "@/lib/worksheet-limits";
import { hasKeys } from "@/lib/contract-values";
import { isWorksheet } from "@/lib/generator-validate";
import { isLocalRequest } from "@/lib/server/local-request";
import { smallJson } from "@/lib/server/small-json";
import { validationFailure, validationUpstream } from "@/lib/server/validation-upstream";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";
export async function POST(request: Request) {
  if (!isLocalRequest(request, true)) return validationFailure(403, "Dostęp tylko z lokalnego panelu.");
  if (new URL(request.url).search) return validationFailure(400, "Parametry przekaż w treści JSON.");
  let data: unknown;
  try { data = await smallJson(request, worksheetPayloadLimit); }
  catch { return validationFailure(400, "Nieprawidłowy lub zbyt duży szkic."); }
  if (!hasKeys(data, ["worksheet"]) || !isWorksheet(data.worksheet)) return validationFailure(422, "Szkic nie spełnia obsługiwanego formatu zadania.");
  return validationUpstream(data.worksheet);
}
