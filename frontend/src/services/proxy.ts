/**
 * Server-only session proxy logic (ADR-011). Used by app/api/proxy/[...path]/route.ts.
 *
 * The browser cannot read the httpOnly token cookies, so it calls this proxy. The proxy
 * attaches the access token, forwards to the configured backend, and on a backend 401
 * refreshes the session once and retries the original request once. Tokens are never
 * logged or returned in a response body.
 */
import { NextResponse, type NextRequest } from "next/server";
import {
  ACCESS_COOKIE,
  REFRESH_COOKIE,
  clearSessionCookies,
  setSessionCookies,
} from "./session";

// Only this fixed set of request headers is forwarded.
const FORWARDED_REQUEST_HEADERS = ["idempotency-key", "x-request-id"] as const;
// Only these response headers are passed back to the browser.
const PASSED_RESPONSE_HEADERS = ["content-type", "x-request-id", "retry-after", "allow"] as const;
const SAFE_SEGMENT = /^[A-Za-z0-9._~-]+$/;
// The login endpoint is the 16.2 server action; it is never proxied.
const BLOCKED_PATHS = new Set(["auth/login"]);

function errorResponse(status: number, code: string, message: string): NextResponse {
  return NextResponse.json(
    { error: { code, message, details: {} } },
    { status, headers: { "Cache-Control": "no-store" } },
  );
}

/** Returns the validated segments, or null when any segment could escape the API prefix. */
export function validatePathSegments(segments: string[] | undefined): string[] | null {
  if (!segments || segments.length === 0) return null;
  for (const segment of segments) {
    if (segment === "." || segment === ".." || !SAFE_SEGMENT.test(segment)) return null;
  }
  return segments;
}

export function backendBaseUrl(): string | null {
  const raw = process.env.API_BASE_URL;
  if (!raw) return null;
  return raw.replace(/\/+$/, "");
}

interface BackendResult {
  status: number;
  body: string;
  headers: Headers;
}

async function callBackend(url: string, init: RequestInit): Promise<BackendResult> {
  const response = await fetch(url, { ...init, cache: "no-store", redirect: "manual" });
  return { status: response.status, body: await response.text(), headers: response.headers };
}

function toResponse(result: BackendResult): NextResponse {
  const headers = new Headers({ "Cache-Control": "no-store" });
  for (const name of PASSED_RESPONSE_HEADERS) {
    const value = result.headers.get(name);
    if (value) headers.set(name, value);
  }
  const noBody = result.status === 204 || result.status === 205 || result.status === 304;
  return new NextResponse(noBody ? null : result.body, { status: result.status, headers });
}

async function refreshAccessToken(base: string, refresh: string): Promise<string | null> {
  try {
    const result = await callBackend(`${base}/auth/refresh/`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ refresh }),
    });
    if (result.status !== 200) return null;
    const parsed: unknown = JSON.parse(result.body);
    if (parsed && typeof parsed === "object" && "access" in parsed && typeof parsed.access === "string" && parsed.access) {
      return parsed.access;
    }
  } catch {
    // Fall through: treat any refresh failure as an expired session.
  }
  return null;
}

export async function handleProxyRequest(request: NextRequest, rawSegments: string[] | undefined): Promise<NextResponse> {
  const segments = validatePathSegments(rawSegments);
  if (!segments) {
    return errorResponse(400, "bad_request", "Invalid path.");
  }
  if (BLOCKED_PATHS.has(segments.join("/"))) {
    return errorResponse(404, "not_found", "Not found.");
  }
  const base = backendBaseUrl();
  if (!base) {
    return errorResponse(500, "server_error", "Internal server error.");
  }

  // The host always comes from configuration; the request only supplies path segments and the query string.
  const target = `${base}/${segments.join("/")}/${request.nextUrl.search}`;
  const method = request.method.toUpperCase();
  const body = method === "GET" || method === "HEAD" ? undefined : await request.text();

  const baseHeaders: Record<string, string> = { Accept: "application/json" };
  const contentType = request.headers.get("content-type");
  if (body !== undefined && contentType) baseHeaders["Content-Type"] = contentType;
  for (const name of FORWARDED_REQUEST_HEADERS) {
    const value = request.headers.get(name);
    if (value) baseHeaders[name] = value;
  }

  const send = (access: string | undefined) =>
    callBackend(target, {
      method,
      headers: access ? { ...baseHeaders, Authorization: `Bearer ${access}` } : baseHeaders,
      body: body || undefined,
    });

  const access = request.cookies.get(ACCESS_COOKIE)?.value;
  const refresh = request.cookies.get(REFRESH_COOKIE)?.value;

  let result = access ? await send(access) : null;
  if (result && result.status !== 401) {
    return toResponse(result);
  }

  // No access token, or the backend rejected it: refresh once, then retry once.
  const newAccess = refresh ? await refreshAccessToken(base, refresh) : null;
  if (!newAccess) {
    const failed = toResponse(
      result ?? {
        status: 401,
        body: JSON.stringify({ error: { code: "not_authenticated", message: "Authentication required.", details: {} } }),
        headers: new Headers({ "content-type": "application/json" }),
      },
    );
    clearSessionCookies(failed.cookies);
    return failed;
  }

  result = await send(newAccess);
  const response = toResponse(result);
  setSessionCookies(response.cookies, { access: newAccess });
  return response;
}
