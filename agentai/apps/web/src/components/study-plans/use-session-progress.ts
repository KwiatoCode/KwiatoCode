"use client";
import { useRef, useState } from "react";
import type { PlanRead } from "@/lib/study-plan-contract";
import type { PlanProgress, SessionChange } from "@/lib/plan-progress-contract";
import { changeSession, fetchPlanProgress, ProgressConflict } from "@/lib/plan-progress-client";
export function useSessionProgress(plan: PlanRead) {
  const [data, setData] = useState<PlanProgress | null>(null), [busy, setBusy] = useState(false);
  const [error, setError] = useState(""), [message, setMessage] = useState(""), [locked, setLocked] = useState(false);
  const pending = useRef<SessionChange | null>(null), sending = useRef(false);
  async function load() {
    if (sending.current || pending.current) return;
    sending.current = true; setBusy(true); setError(""); setMessage(""); setData(null);
    try { setData(await fetchPlanProgress(plan)); }
    catch { setError("Nie potwierdzono odczytu. Nie zakładamy, że wszystkie sesje są do zrobienia. Ponów odczyt."); }
    finally { sending.current = false; setBusy(false); }
  }
  async function save(number?: number, status?: SessionChange["status"]) {
    if (sending.current) return;
    const request = pending.current ?? (data && number && status ? { request_id: crypto.randomUUID(), session_number: number,
      expected_revision: data.revision, status, confirmed: true as const } : null);
    if (!request) return;
    pending.current = request; sending.current = true; setBusy(true); setLocked(true); setError(""); setMessage("");
    try {
      const result = await changeSession(plan, request); setData(result.progress); pending.current = null; setLocked(false);
      setMessage(result.progress.revision > result.revision ? "Zapis potwierdzony. Wyświetlono także późniejsze zmiany; sprawdź aktualny status sesji." : "Status zapisany w bazie. Plan i oceny pozostały bez zmian.");
    } catch (e) {
      if (e instanceof ProgressConflict) { pending.current = null; setLocked(false); setData(null); setError("Stan lub ID zmienił się, np. w drugiej karcie. Odczytaj statusy i dopiero wtedy podejmij nową decyzję."); }
      else setError("Zapis niepotwierdzony. Nie zmieniaj kolejnej sesji — ponów ten sam zapis. Po F5 najpierw odczytaj statusy.");
    } finally { sending.current = false; setBusy(false); }
  }
  return { data, busy, locked, error, message, load, save };
}
