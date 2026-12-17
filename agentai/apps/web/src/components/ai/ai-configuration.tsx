"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import type { AIStatus } from "@/lib/ai-contract";
import { isAIStatus } from "@/lib/ai-validate";
import { smallJson } from "@/lib/server/small-json";
import { AiPolicyDetails } from "./ai-policy-details";

type State = { kind: "loading" } | { kind: "error" } | { kind: "ok"; data: AIStatus };
export function AiConfiguration() {
  const [state, setState] = useState<State>({ kind: "loading" });
  const active = useRef<AbortController | null>(null);
  const refresh = useCallback(async () => {
    active.current?.abort();
    const controller = new AbortController(); active.current = controller;
    setState({ kind: "loading" });
    const timeout = setTimeout(() => controller.abort(), 8000);
    try {
      const response = await fetch("/api/ai/status", { cache: "no-store", signal: controller.signal });
      if (!response.ok) { await response.body?.cancel(); throw new Error("Unavailable"); }
      const data = await smallJson(response, 8192);
      if (!isAIStatus(data)) throw new Error("Invalid response");
      if (active.current === controller) setState({ kind: "ok", data });
    } catch {
      if (active.current === controller) setState({ kind: "error" });
    } finally { clearTimeout(timeout); }
  }, []);
  useEffect(() => {
    const timer = setTimeout(() => { void refresh(); }, 0);
    return () => {
      clearTimeout(timer); const old = active.current; active.current = null; old?.abort();
    };
  }, [refresh]);
  return <section className="panel settings-note" aria-label="Konfiguracja AI" aria-busy={state.kind === "loading"}>
    <p className="eyebrow">ETAP 12A / PRZYGOTOWANIE AI</p>
    <h2>Konfiguracja przyszłego połączenia</h2>
    {state.kind === "loading" && <p role="status">Odczytuję ustawienia lokalnego API…</p>}
    {state.kind === "error" && <p role="alert">Nie udało się odczytać ustawień.
      Sprawdź API i plik ai-policy.json. Ten komunikat nie oznacza połączenia z OpenAI.</p>}
    {state.kind === "ok" && <AiPolicyDetails status={state.data} />}
    <button className="button secondary" type="button" onClick={() => { void refresh(); }}
      disabled={state.kind === "loading"}>Odśwież konfigurację</button>
    <p>Odczyt nie łączy się z OpenAI. Nie wpisuj tutaj klucza, hasła ani danych uczniów.</p>
    <small>Ustawienia edytujesz lokalnie przez polecenie dev.ps1 ai-config.
      Po zapisaniu pliku odśwież konfigurację. Panel nie edytuje pliku.</small>
  </section>;
}
