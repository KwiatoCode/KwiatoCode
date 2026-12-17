"use client";
import { navigateAfterAuth } from "./navigation";
import { useState } from "react";
export function AccountMenu() {
  const [error, setError] = useState("");
  return <div className="account-menu"><a href="/konto">Zmień hasło</a>{" "}<button type="button" onClick={async () => {
    try {
      const response = await fetch("/api/auth/logout", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
      if (![204, 401].includes(response.status)) throw new Error();
      navigateAfterAuth("/logowanie");
    } catch { setError("Nie potwierdzono wylogowania. Spróbuj ponownie."); }
  }}>Wyloguj</button>{error && <p role="alert">{error}</p>}</div>;
}
