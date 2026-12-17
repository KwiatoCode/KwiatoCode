import { materialId } from "../material-validate";
import { readEdition, type Audience } from "../edition-validate";
import { renderDocx, docxMime } from "../editions/docx";
import { editionUpstream } from "./edition-upstream";
import { isLocalRequest } from "./local-request";
import { failure, privateHeaders } from "./students-upstream";

export async function docxDocument(request: Request, id: string, audience: Audience): Promise<Response> {
  if (!isLocalRequest(request)) return failure(403, "Otwórz DOCX z lokalnego panelu.");
  if (!materialId(id)) return failure(404, "Nie znaleziono materiału.");
  if (new URL(request.url).search !== "") return failure(400, "DOCX nie przyjmuje dodatkowych parametrów.");
  const response = await editionUpstream(id, audience);
  if (!response.ok) return response;
  try {
    const edition = readEdition(await response.json(), id, audience);
    const data = renderDocx(edition, id, audience);
    return new Response(new Uint8Array(data), { headers: { ...privateHeaders,
      "Content-Type": docxMime, "Content-Disposition": `attachment; filename="agentai-${id}-${audience === "student" ? "uczen" : "nauczyciel"}.docx"`,
      "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
    } });
  } catch { return failure(502, "Dokument nie przeszedł kontroli formatu. Nie utworzono DOCX."); }
}
