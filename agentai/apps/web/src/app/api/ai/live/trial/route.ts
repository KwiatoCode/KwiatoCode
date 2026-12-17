import { isLocalRequest } from "@/lib/server/local-request";
import { liveFailure, liveUpstream } from "@/lib/server/ai-live-upstream";
import { smallJson } from "@/lib/server/small-json";
import { isTrialRequest } from "@/lib/ai-live-validate";
export const dynamic = "force-dynamic";
export async function POST(request: Request) {
  if (!isLocalRequest(request, true)) return liveFailure(403, "Brak dostępu.");
  if (new URL(request.url).search) return liveFailure(400, "Nie przyjmujemy parametrów.");
  try {
    const data = await smallJson(request, 2048);
    if (!isTrialRequest(data)) return liveFailure(422, "Wymagane świadome potwierdzenie kosztu i poprawne ID.");
    return liveUpstream("trial", data);
  } catch { return liveFailure(422, "Nieprawidłowy format próby."); }
}
