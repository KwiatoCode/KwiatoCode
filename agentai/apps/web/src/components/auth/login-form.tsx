"use client";
import { navigateAfterAuth } from "./navigation";
import { useState } from "react";
export function LoginForm({ change = false }: { change?: boolean }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  return <form className="panel auth-card" onSubmit={async event => {
    event.preventDefault(); if (busy) return;
    const data = new FormData(event.currentTarget);
    const body = change ? { current_password: data.get("current"), new_password: data.get("password") } :
      { username: data.get("username"), password: data.get("password") };
    setBusy(true); setError("");
    try {
      const response = await fetch(`/api/auth/${change ? "password" : "login"}`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), cache: "no-store",
      });
      if (!response.ok) { const result = await response.json(); throw new Error(result.detail ?? "Nie potwierdzono logowania."); }
      if (change) { navigateAfterAuth("/logowanie?changed=1"); return; }
      const identity = await response.json();
      navigateAfterAuth(identity.must_change_password ? "/konto" : identity.role === "STUDENT" ? "/nauka" : "/");
    } catch (problem) { setError(problem instanceof Error ? problem.message : "Brak połączenia."); }
    finally { setBusy(false); }
  }}>
    <h1>{change ? "Zmień hasło" : "Zaloguj się"}</h1>
    <p>{change ? "Zmiana hasła wyloguje wszystkie sesje. Następnie zaloguj się nowym hasłem." : "Użyj konta otrzymanego od nauczyciela."}</p>
    {!change && <label>Login<input name="username" required autoComplete="username" minLength={3} maxLength={64} /></label>}
    {change && <label>Dotychczasowe hasło<input name="current" type="password" required autoComplete="current-password" minLength={15} maxLength={128} /></label>}
    <label>{change ? "Nowe hasło (minimum 15 znaków)" : "Hasło"}<input name="password" type="password" required
      autoComplete={change ? "new-password" : "current-password"} minLength={15} maxLength={128} /></label>
    {error && <p role="alert">{error}</p>}
    <button type="submit" className="button primary" disabled={busy}>{busy ? "Proszę czekać…" : change ? "Zmień hasło i wyloguj" : "Zaloguj"}</button>
    {!change && <p>Nie pamiętasz hasła? Poproś nauczyciela o nowe hasło startowe.</p>}
  </form>;
}
