/**
 * Server-only backend sign-in call for the login server action (16.2). Do not import from
 * client code. services/ is the only place that calls fetch. The password and tokens are
 * never logged; tokens are returned only to the caller, which stores them in httpOnly cookies.
 */
import { backendBaseUrl } from "./proxy";

export type LoginRequestResult =
  | { status: "success"; tokens: { access: string; refresh: string } }
  | { status: "invalid_credentials" }
  | { status: "throttled"; retryAfter?: number }
  | { status: "unavailable" };

function parseTokens(body: unknown): { access: string; refresh: string } | null {
  if (!body || typeof body !== "object") return null;
  const { access, refresh } = body as Record<string, unknown>;
  if (typeof access === "string" && access && typeof refresh === "string" && refresh) {
    return { access, refresh };
  }
  return null;
}

function parseRetryAfter(value: string | null): number | undefined {
  if (value === null || !/^\d{1,6}$/.test(value)) return undefined;
  const seconds = Number(value);
  return seconds > 0 ? seconds : undefined;
}

export async function loginRequest(email: string, password: string): Promise<LoginRequestResult> {
  const base = backendBaseUrl();
  if (!base) return { status: "unavailable" };

  let response: Response;
  try {
    response = await fetch(`${base}/auth/login/`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ email, password }),
      cache: "no-store",
      redirect: "manual",
    });
  } catch {
    return { status: "unavailable" };
  }

  if (response.status === 401) return { status: "invalid_credentials" };
  if (response.status === 429) {
    const retryAfter = parseRetryAfter(response.headers.get("retry-after"));
    return retryAfter === undefined ? { status: "throttled" } : { status: "throttled", retryAfter };
  }
  if (response.status !== 200) return { status: "unavailable" };

  try {
    const tokens = parseTokens(await response.json());
    return tokens ? { status: "success", tokens } : { status: "unavailable" };
  } catch {
    return { status: "unavailable" };
  }
}
