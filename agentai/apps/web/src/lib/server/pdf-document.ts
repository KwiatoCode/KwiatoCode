import { materialId } from "../material-validate";
import { readEdition, type Audience } from "../edition-validate";
import { escapeHtml } from "../editions/render";
import { pdfMarkup } from "../editions/pdf-markup";
import { editionUpstream } from "./edition-upstream";
import { isLocalRequest } from "./local-request";
import { renderPdf, PdfBusyError } from "./pdf-process";
const headers = { "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "no-referrer", "X-Robots-Tag": "noindex, nofollow", "X-Frame-Options": "DENY" };
function failure(status: number, message: string): Response {
  return new Response('<!doctype html><html lang="pl"><meta charset="utf-8"><title>PDF niedostępny</title>' +
    `<h1>PDF niedostępny</h1><p>${escapeHtml(message)}</p></html>`, { status, headers: { ...headers,
      "Content-Type": "text/html; charset=utf-8", "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'" } });
}
export async function pdfDocument(request: Request, id: string, audience: Audience,
  renderer: typeof renderPdf = renderPdf): Promise<Response> {
  if (!isLocalRequest(request)) return failure(403, "Otwórz PDF z lokalnego panelu.");
  if (!materialId(id)) return failure(404, "Nie znaleziono materiału.");
  const query = new URL(request.url).search;
  if (query !== "" && query !== "?download=1") return failure(400, "Nieprawidłowe parametry PDF.");
  const response = await editionUpstream(id, audience);
  if (!response.ok) {
    await response.body?.cancel();
    const messages: Record<number, string> = { 403: "Dostęp zablokowany.", 404: "Nie znaleziono materiału.",
      409: "Najpierw przejrzyj i zatwierdź materiał. PDF nie został utworzony." };
    return failure(response.status, messages[response.status] ?? "API nie odpowiada lub zwróciło błędne dane. Ponów próbę.");
  }
  let html: string;
  try { html = pdfMarkup(readEdition(await response.json(), id, audience)); }
  catch { return failure(502, "Dokument nie przeszedł kontroli formatu."); }
  try {
    const data = await renderer(html, audience);
    const name = audience === "student" ? "uczen" : "nauczyciel";
    return new Response(new Uint8Array(data), { headers: { ...headers, "Content-Type": "application/pdf",
      "Content-Disposition": `${query ? "attachment" : "inline"}; filename="agentai-${id}-${name}.pdf"` } });
  } catch (error) {
    if (error instanceof PdfBusyError) return failure(429, "Trwa eksport innego PDF. Spróbuj ponownie po jego zakończeniu.");
    return failure(503, "Nie udało się utworzyć PDF. Materiał pozostaje zapisany. Ponów próbę lub sprawdź instalację Etapu 11.");
  }
}
