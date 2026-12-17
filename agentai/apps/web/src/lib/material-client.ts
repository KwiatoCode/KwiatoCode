import type { MaterialCreate, MaterialPage } from "./material-contract";
import { isMaterialCreate, isMaterialPage, materialId, readMaterial } from "./material-validate";

async function call(path: string, options: RequestInit = {}) {
  let response: Response;
  try { response = await fetch(path, { ...options, cache: "no-store", redirect: "error",
    signal: options.signal ?? AbortSignal.timeout(15000) }); }
  catch { throw new Error("Nie potwierdzono operacji. Sprawdź bibliotekę lub ponów bez zmiany danych."); }
  if (!response.ok) {
    const messages: Record<number, string> = { 404: "Nie znaleziono materiału.", 409: "Identyfikator zapisu jest zajęty. Sprawdź bibliotekę.",
      422: "Sprawdź tytuł i format szkicu.", 403: "Dostęp do materiałów jest zablokowany." };
    throw new Error(messages[response.status] ?? "Nie potwierdzono operacji. Ponów bez zmiany danych albo sprawdź bibliotekę.");
  }
  return response.json() as Promise<unknown>;
}
export async function saveMaterial(input: MaterialCreate) {
  if (!isMaterialCreate(input)) throw new Error("Sprawdź tytuł i szkic.");
  return readMaterial(await call("/api/materials", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input) }), input);
}
export async function fetchMaterials(offset: number, signal: AbortSignal): Promise<MaterialPage> {
  const result = await call(`/api/materials?offset=${offset}`, { signal });
  if (!isMaterialPage(result) || result.offset !== offset) throw new Error("Nieprawidłowa lista materiałów.");
  return result;
}
export async function fetchMaterial(id: string, signal: AbortSignal) {
  if (!materialId(id)) throw new Error("Nie znaleziono materiału.");
  return readMaterial(await call(`/api/materials/${id}`, { signal }), id);
}
