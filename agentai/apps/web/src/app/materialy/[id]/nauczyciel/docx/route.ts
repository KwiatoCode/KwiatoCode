import { docxDocument } from "@/lib/server/docx-document";
export const dynamic = "force-dynamic";
export const runtime = "nodejs";
export async function GET(request: Request, context: { params: Promise<{ id: string }> }) {
  const { id } = await context.params;
  return docxDocument(request, id, "teacher");
}
