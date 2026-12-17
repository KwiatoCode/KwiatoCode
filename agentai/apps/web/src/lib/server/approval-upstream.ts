import { worksheetPayloadLimit } from "../worksheet-limits";
import type { ApprovalRequest } from "../material-contract";
import { isAllowedApiOrigin } from "../api-origin";
import { approvalHash } from "../approval-validate";
import { materialId, readMaterial } from "../material-validate";
import { serviceHeaders } from "./local-request";
import { smallJson } from "./small-json";
import { failure, privateHeaders } from "./students-upstream";

export async function approvalUpstream(id: string, body: ApprovalRequest) {
  const origin = process.env.AGENTAI_API_ORIGIN ?? "http://127.0.0.1:8000";
  if (!isAllowedApiOrigin(origin, process.env.AGENTAI_CONTAINER_MODE === "1") || !materialId(id)) {
    return failure(503, "Brak bezpiecznego połączenia z API.");
  }
  try {
    const upstream = await fetch(`${origin}/materials/${id}/approve`, {
      method: "POST", headers: { "Content-Type": "application/json", ...await serviceHeaders() },
      body: JSON.stringify(body), cache: "no-store", redirect: "error", signal: AbortSignal.timeout(10000),
    });
    if (upstream.headers.get("x-agentai-service") !== "agentai-api") return failure(502, "Odpowiedział inny serwis.");
    if (!upstream.ok) {
      await upstream.body?.cancel();
      const messages: Record<number, string> = { 403: "Dostęp zablokowany.", 404: "Nie znaleziono materiału.",
        409: "Zatwierdzenie zablokowane. Sprawdź aktualną treść oraz raport.", 422: "Wymagane potwierdzenie przeglądu." };
      return failure(upstream.status in messages ? upstream.status : 503,
        messages[upstream.status] ?? "Nie potwierdzono decyzji. Odczytaj status z bazy lub ponów próbę.");
    }
    try {
      const material = await readMaterial(await smallJson(upstream, worksheetPayloadLimit), id);
      if (upstream.status !== 200 || material.status !== "READY" || await approvalHash(material) !== body.expected_hash) {
        throw Error("Wrong acknowledgement");
      }
      return Response.json(material, { headers: privateHeaders });
    } catch { return failure(502, "Nie potwierdzono zatwierdzenia tej treści. Odczytaj status ponownie."); }
  } catch { return failure(503, "Nie potwierdzono decyzji. Odczytaj status z bazy lub ponów próbę."); }
}
