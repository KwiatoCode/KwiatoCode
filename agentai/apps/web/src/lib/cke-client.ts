import type { SourceFilters } from "./cke-contract";
import { isSourceHistory, isSourcePage, pageMatches, sourceId, sourceQuery } from "./cke-validate";
export async function fetchSources(filters: SourceFilters, signal?: AbortSignal) {
  const response = await fetch("/api/cke/sources" + sourceQuery(filters), { cache: "no-store", redirect: "error", signal });
  if (!response.ok) throw new Error("Nie potwierdzono odczytu katalogu CKE.");
  const data: unknown = await response.json();
  if (!isSourcePage(data) || !pageMatches(data, filters)) throw new Error("Nieprawidłowa odpowiedź katalogu.");
  return data;
}
export async function fetchSourceHistory(id: string) {
  if (!sourceId(id)) throw new Error("Nieprawidłowy identyfikator źródła.");
  const response = await fetch("/api/cke/sources/" + id, { cache: "no-store", redirect: "error", signal: AbortSignal.timeout(15000) });
  if (!response.ok) throw new Error("Nie potwierdzono odczytu historii źródła.");
  const data: unknown = await response.json();
  if (!isSourceHistory(data) || data.source_id !== id) throw new Error("Nieprawidłowa historia źródła.");
  return data;
}
