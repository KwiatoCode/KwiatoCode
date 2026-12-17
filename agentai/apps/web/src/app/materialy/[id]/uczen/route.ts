import { editionDocument } from "@/lib/server/edition-document";
export const runtime = "nodejs";
export const dynamic = "force-dynamic";
export async function GET(request: Request, context: { params: Promise<{ id: string }> }) {
  const { id } = await context.params;
  return editionDocument(request, id, "student");
}
