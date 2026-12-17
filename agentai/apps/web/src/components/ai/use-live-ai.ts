"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import type { LiveStatus, TrialRequest } from "@/lib/ai-live-contract";
import { isCallView, isLiveStatus, isTrialRequest } from "@/lib/ai-live-validate";
import { smallJson } from "@/lib/server/small-json";
const STORAGE = "agentai-live-trial-v1";
export function useLiveAI() {
  const [status, setStatus] = useState<LiveStatus | null>(null);
  const [pending, setPending] = useState<TrialRequest | null>(null);
  const [busy, setBusy] = useState(false); const [error, setError] = useState("");
  const lock = useRef(false); const mounted = useRef(true);
  const refresh = useCallback(async () => {
    try {
      const response = await fetch("/api/ai/live/status", { cache: "no-store", signal: AbortSignal.timeout(8000) });
      if (!response.ok) throw new Error("Nie można odczytać konfiguracji. Sprawdź plik ai-live.json i API.");
      const data = await smallJson(response, 32768);
      if (!isLiveStatus(data)) throw new Error("Nieprawidłowy rejestr AI.");
      if (mounted.current) { setStatus(data); setError(""); }
    } catch (e) { if (mounted.current) { setStatus(null); setError(e instanceof Error ? e.message : "Błąd odczytu."); } }
  }, []);
  useEffect(() => {
    mounted.current = true;
    const timer = setTimeout(() => {
      try { const data: unknown = JSON.parse(sessionStorage.getItem(STORAGE) ?? "null"); if (isTrialRequest(data)) setPending(data); } catch { /* no credential storage */ }
      void refresh();
    }, 0);
    return () => { mounted.current = false; clearTimeout(timer); };
  }, [refresh]);
  async function send(difficulty: "P0" | "P1") {
    if (!status || lock.current) return;
    const request: TrialRequest = pending ?? { request_id: crypto.randomUUID(), difficulty, policy_hash: status.policy_hash, confirm_paid: true };
    try { sessionStorage.setItem(STORAGE, JSON.stringify(request)); }
    catch { setError("Nie można zapamiętać ID próby. Włącz pamięć sesji przeglądarki; niczego nie wysłano."); return; }
    setPending(request); lock.current = true; setBusy(true); setError("");
    try {
      const response = await fetch("/api/ai/live/trial", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(request), signal: AbortSignal.timeout(80000) });
      if (!response.ok) throw new Error(`Nie potwierdzono próby (HTTP ${response.status}). Sprawdź rejestr; zachowano to samo ID.`);
      const data = await smallJson(response, 32768);
      if (!isCallView(data) || data.request_id !== request.request_id) throw new Error("Niepotwierdzona odpowiedź. Sprawdź rejestr.");
      await refresh();
    } catch (e) { if (mounted.current) setError(e instanceof Error ? e.message : "Nie potwierdzono operacji."); }
    finally { lock.current = false; if (mounted.current) setBusy(false); }
  }
  function newTrial() { sessionStorage.removeItem(STORAGE); setPending(null); }
  return { status, pending, busy, error, refresh, send, newTrial };
}
