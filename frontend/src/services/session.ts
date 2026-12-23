/**
 * Session cookie constants and options, shared by the API proxy (16.1), the login
 * server action and the middleware (16.2). Server-only: do not import from client code.
 * Tokens live only in these httpOnly cookies; browser code never reads them (Requirement 9.2).
 */
export const ACCESS_COOKIE = "piq_access";
export const REFRESH_COOKIE = "piq_refresh";

// Lifetimes follow ADR-002 defaults (15 minutes, 7 days). The backend still enforces expiry.
export const ACCESS_COOKIE_MAX_AGE_SECONDS = 15 * 60;
export const REFRESH_COOKIE_MAX_AGE_SECONDS = 7 * 24 * 60 * 60;

export interface SessionCookieOptions {
  httpOnly: true;
  secure: true;
  sameSite: "strict";
  path: "/";
  maxAge: number;
}

export function accessCookieOptions(): SessionCookieOptions {
  return { httpOnly: true, secure: true, sameSite: "strict", path: "/", maxAge: ACCESS_COOKIE_MAX_AGE_SECONDS };
}

export function refreshCookieOptions(): SessionCookieOptions {
  return { httpOnly: true, secure: true, sameSite: "strict", path: "/", maxAge: REFRESH_COOKIE_MAX_AGE_SECONDS };
}

/** Minimal cookie writer implemented by NextResponse.cookies and the server action cookie store. */
export interface CookieWriter {
  set(name: string, value: string, options: SessionCookieOptions): unknown;
  delete?(name: string): unknown;
}

export function setSessionCookies(writer: CookieWriter, tokens: { access: string; refresh?: string }): void {
  writer.set(ACCESS_COOKIE, tokens.access, accessCookieOptions());
  if (tokens.refresh) {
    writer.set(REFRESH_COOKIE, tokens.refresh, refreshCookieOptions());
  }
}

/** Expire both cookies by setting an empty value with maxAge 0 (same attributes as when set). */
export function clearSessionCookies(writer: CookieWriter): void {
  writer.set(ACCESS_COOKIE, "", { ...accessCookieOptions(), maxAge: 0 });
  writer.set(REFRESH_COOKIE, "", { ...refreshCookieOptions(), maxAge: 0 });
}
