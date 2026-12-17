import { NextRequest, NextResponse } from "next/server";
import { internetMode, publicOrigin, sessionCookie } from "@/lib/server/access-config";
import { authUpstream, isIdentity } from "@/lib/server/auth-upstream";
export async function proxy(request: NextRequest) {
  try {
    if (!internetMode()) return NextResponse.next();
    const origin = publicOrigin();
    if (request.headers.get("host") !== new URL(origin).host) return new NextResponse("Nieprawidłowy adres.", { status: 403 });
    const path = request.nextUrl.pathname;
    if (path === "/logowanie") return NextResponse.next();
    const response = await authUpstream("me", undefined, request.cookies.get(sessionCookie)?.value ?? "");
    if (response.status === 401) return NextResponse.redirect(new URL("/logowanie", origin));
    if (!response.ok) return new NextResponse("Dostęp chwilowo niedostępny.", { status: 503, headers: { "Cache-Control": "no-store" } });
    const identity: unknown = await response.json();
    if (!isIdentity(identity)) throw new Error("Invalid identity");
    if (identity.must_change_password && path !== "/konto") return NextResponse.redirect(new URL("/konto", origin));
    if (identity.role === "STUDENT" && !["/nauka", "/konto"].includes(path) && !/^\/nauka\/zestawy\/[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(path)) return NextResponse.redirect(new URL("/nauka", origin));
    return NextResponse.next();
  } catch { return new NextResponse("Dostęp chwilowo niedostępny.", { status: 503 }); }
}
export const config = { matcher: ["/((?!api/|_next/|favicon.ico|robots.txt).*)"] };
