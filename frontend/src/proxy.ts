import { NextResponse, type NextRequest } from "next/server";
import { ACCESS_COOKIE, REFRESH_COOKIE } from "@/services/session";

// Next's route-protection proxy (formerly "middleware", ADR-012); distinct from the API session proxy (app/api/proxy, services/proxy.ts).
/**
 * Redirects to /login when no session cookie is present. A refresh cookie alone is enough
 * because the API proxy can refresh the access token. This is a presence check only; the
 * backend verifies every token (Requirement 1.8, R-12).
 */
const PUBLIC_PREFIXES = ["/login", "/api/proxy"];

function isPublicPath(pathname: string): boolean {
  return PUBLIC_PREFIXES.some((prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`));
}

export function proxy(request: NextRequest): NextResponse {
  const { pathname } = request.nextUrl;
  if (isPublicPath(pathname)) return NextResponse.next();
  if (request.cookies.get(ACCESS_COOKIE)?.value || request.cookies.get(REFRESH_COOKIE)?.value) {
    return NextResponse.next();
  }
  return NextResponse.redirect(new URL("/login", request.url));
}

export const config = {
  matcher: ["/((?!(?:login|api/proxy)(?:/|$)|_next/static|_next/image|favicon\\.ico$|.*\\.[A-Za-z0-9]+$).*)"],
};
