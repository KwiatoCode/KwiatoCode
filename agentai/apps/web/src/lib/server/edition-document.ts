import { materialId } from "../material-validate";
import { readEdition, type Audience } from "../edition-validate";
import { documentPolicy, escapeHtml, renderEdition } from "../editions/render";
import { editionUpstream } from "./edition-upstream";
import { isLocalRequest } from "./local-request";
const headers = { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store",
  "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer",
  "X-Robots-Tag": "noindex, nofollow", "Content-Security-Policy": documentPolicy + "; frame-ancestors 'none'" };
function errorPage(status: number, message: string): Response {
  return new Response('<!doctype html><html lang="pl"><meta charset="utf-8"><title>Dokument niedostępny</title>' +
    `<h1>Dokument niedostępny</h1><p>${escapeHtml(message)}</p></html>`, { status, headers });
}
export async function editionDocument(request: Request, id: string, audience: Audience): Promise<Response> {
  if (!isLocalRequest(request)) return errorPage(403, "Otwórz wersję z lokalnego panelu korepetytora.");
  if (!materialId(id)) return errorPage(404, "Nie znaleziono materiału.");
  const query = new URL(request.url).search;
  if (query !== "" && query !== "?download=1") return errorPage(400, "Nieprawidłowe parametry dokumentu.");
  const result = await editionUpstream(id, audience);
  if (!result.ok) {
    const messages: Record<number, string> = { 403: "Dostęp zablokowany.", 404: "Nie znaleziono materiału.",
      409: "Najpierw zatwierdź materiał w panelu. Nie utworzono wersji do udostępnienia." };
    await result.body?.cancel();
    return errorPage(result.status, messages[result.status] ?? "Nie udało się odczytać dokumentu. Ponów próbę z panelu.");
  }
  try {
    const edition = readEdition(await result.json(), id, audience);
    const name = audience === "student" ? "uczen" : "nauczyciel";
    const download: Record<string, string> = query ? { "Content-Disposition": `attachment; filename="agentai-${id}-${name}.html"` } : {};
    return new Response(renderEdition(edition), { headers: { ...headers, ...download } });
  } catch { return errorPage(502, "Dokument nie przeszedł kontroli formatu."); }
}
