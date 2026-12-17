import type { Metadata } from "next";
import type { ReactNode } from "react";
import { AppShell } from "@/components/app-shell";
import "./globals.css";
import { internetMode } from "@/lib/server/access-config";
import { authUpstream, isIdentity } from "@/lib/server/auth-upstream";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: { default: "AgentAI Korepetycje", template: "%s | AgentAI Korepetycje" },
  description: "Lokalny warsztat korepetytora matematyki: materiały, wyniki, plany nauki i źródła CKE.",
  robots: { index: false, follow: false },
};
export default async function RootLayout({ children }: { children: ReactNode }) {
  const internet = internetMode();
  let role: "TEACHER" | "STUDENT" | undefined;
  if (internet) {
    const response = await authUpstream("me");
    if (response.ok) { const identity: unknown = await response.json(); if (isIdentity(identity)) role = identity.role; }
  }
  return <html lang="pl" data-scroll-behavior="smooth"><body><AppShell internet={internet} role={role}>{children}</AppShell></body></html>;
}
