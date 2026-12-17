"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState, type ReactNode } from "react";
import { navigation } from "@/lib/navigation";
import { Icon } from "./icon";
import { AccountMenu } from "./auth/account-menu";

export function AppShell({ children, internet = false, role }: { children: ReactNode; internet?: boolean; role?: "TEACHER" | "STUDENT" }) {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const publicView = internet && !role;
  const items = internet && role !== "TEACHER" ? [{ href: "/nauka", label: "Moja nauka", icon: "home" as const }] : navigation;
  const active = (href: string) => href === "/" ? pathname === "/" : pathname === href || pathname.startsWith(href + "/");
  const title = items.find(item => active(item.href))?.label ?? (pathname === "/konto" ? "Twoje konto" : "Warsztat matematyczny");
  return <div id="app-shell" className={publicView ? "public-shell" : "workspace-shell"} data-interface="studio-2026-09">
    <a className="skip-link" href="#main">Przejdź do treści</a>
    <header className="site-header">
      <div className="header-inner">
        <Link href="/" className="brand" aria-label="AgentAI — strona główna" onClick={() => setOpen(false)}>
          <span className="brand-mark" aria-hidden="true">∑</span><span><strong>AgentAI</strong><small>KOREPETYCJE</small></span>
        </Link>
        {!publicView && <><button className="mobile-toggle" type="button" aria-expanded={open} aria-controls="main-navigation" onClick={() => setOpen(!open)}><Icon name="menu" /> Menu</button>
          <p className="nav-caption">TWÓJ WARSZTAT</p>
          <nav id="main-navigation" className={`main-nav ${open ? "is-open" : ""}`} aria-label="Nawigacja główna">
            {items.map(item => <Link key={item.href} href={item.href} onClick={() => setOpen(false)} aria-current={active(item.href) ? "page" : undefined}><Icon name={item.icon} />{item.label}<span className="nav-dot" aria-hidden="true" /></Link>)}
          </nav>
          <div className="sidebar-note"><span className="sidebar-orbit" aria-hidden="true">π</span><strong>Małe kroki.<br />Duże możliwości.</strong><p>Przestrzeń do spokojnej pracy z matematyką.</p></div>
          <div className="sidebar-foot"><Icon name="lock" width="15" height="15" /><span>{role === "STUDENT" ? "Twoja przestrzeń nauki" : "Panel nauczyciela"}</span></div>
        </>}
      </div>
    </header>
    <div className="workspace-body">
      {!publicView && <div className="workspace-topbar"><div><span className="topbar-caption">Matematyka /</span> <strong>{title}</strong></div><div className="topbar-account"><span className="role-label">{role === "STUDENT" ? "Uczeń" : "Nauczyciel"}</span>{internet && role && <AccountMenu />}</div></div>}
      <main id="main" tabIndex={-1} className="main-content">{children}</main>
      <footer className="site-footer"><span>AgentAI Korepetycje · Twój warsztat matematyczny</span><span>{internet ? "Połączenie przez HTTPS" : "Praca lokalna"}</span></footer>
    </div>
  </div>;
}
