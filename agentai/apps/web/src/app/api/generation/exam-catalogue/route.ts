import { catalogueUpstream } from "@/lib/server/generator-catalogue-upstream";
import { generatorFailure } from "@/lib/server/generator-upstream";
import { isLocalRequest } from "@/lib/server/local-request";
export const dynamic = "force-dynamic";
export const runtime = "nodejs";
export async function GET(request: Request) {
  if (!isLocalRequest(request)) return generatorFailure(403, "Dostęp do generatora jest zablokowany.");
  if (new URL(request.url).search) return generatorFailure(400, "Katalog nie przyjmuje parametrów.");
  return catalogueUpstream(true);
}
