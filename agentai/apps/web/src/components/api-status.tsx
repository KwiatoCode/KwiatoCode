"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { isHealthResponse } from "@/lib/health";
import styles from "./api-status.module.css";

type State = "checking" | "online" | "offline";
const messages: Record<State, string> = {
  checking: "Sprawdzam połączenie z API…",
  online: "API połączone — Python odpowiada",
  offline: "API niedostępne — sprawdź terminal aplikacji",
};

export function ApiStatus() {
  const [state, setState] = useState<State>("checking");
  const request = useRef<AbortController | null>(null);
  const check = useCallback(async () => {
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    const timer = setTimeout(() => controller.abort(), 5000);
    try {
      const response = await fetch("/api/health", {
        cache: "no-store", signal: controller.signal,
      });
      const data: unknown = await response.json();
      if (request.current === controller) {
        setState(response.ok && isHealthResponse(data) ? "online" : "offline");
      }
    } catch {
      if (request.current === controller) setState("offline");
    } finally { clearTimeout(timer); }
  }, []);
  useEffect(() => {
    const initial = setTimeout(() => { void check(); }, 0);
    const repeat = setInterval(() => { void check(); }, 15000);
    return () => {
      clearTimeout(initial); clearInterval(repeat);
      const current = request.current;
      request.current = null;
      current?.abort();
    };
  }, [check]);
  return (
    <section className={`${styles.card} ${styles[state]}`} aria-label="Połączenie z backendem">
      <div><p className={styles.label}>POŁĄCZENIE Z PYTHONEM</p>
        <p role="status" aria-live="polite" data-api-state={state}>
          <span className={styles.dot} aria-hidden="true" />{messages[state]}
        </p>
        <p className={styles.detail}>Sprawdzenie API co 15 sekund · bez wywołań AI</p>
      </div>
      <button className="button secondary" type="button" onClick={() => { void check(); }}>
        Sprawdź ponownie
      </button>
    </section>
  );
}
