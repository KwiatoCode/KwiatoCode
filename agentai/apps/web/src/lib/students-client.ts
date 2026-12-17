import type { StudentCreate, StudentPage, StudentRead } from "./students-contract";
import { isStudent, isStudentPage } from "./students-validate";

async function localFetch(url: string, init: RequestInit): Promise<Response> {
  try { return await fetch(url, init); }
  catch { throw new Error("Brak potwierdzenia z panelu. Sprawdź Docker i listę uczniów; ponów zapis bez zmiany danych."); }
}
async function responseData(response: Response): Promise<unknown> {
  let data: unknown;
  try { data = await response.json(); }
  catch { throw new Error("Nieprawidłowa odpowiedź panelu. Sprawdź połączenie i odśwież listę."); }
  if (!response.ok) {
    const detail = typeof data === "object" && data !== null && "detail" in data ? data.detail : null;
    throw new Error(typeof detail === "string" ? detail : "Nie udało się połączyć z API.");
  }
  return data;
}
export async function fetchStudents(offset: number, signal: AbortSignal): Promise<StudentPage> {
  const response = await localFetch(`/api/students?offset=${offset}&limit=20`, {
    cache: "no-store", signal, credentials: "same-origin",
  });
  const data = await responseData(response);
  if (!isStudentPage(data)) throw new Error("Odpowiedź listy ma nieprawidłowy format.");
  return data;
}
export async function saveStudent(input: StudentCreate): Promise<StudentRead> {
  const response = await localFetch("/api/students", {
    method: "POST", headers: { "Content-Type": "application/json" },
    credentials: "same-origin", body: JSON.stringify(input), signal: AbortSignal.timeout(12000),
  });
  const data = await responseData(response);
  if (!isStudent(data)) throw new Error("Nie otrzymano poprawnego potwierdzenia zapisu.");
  return data;
}
