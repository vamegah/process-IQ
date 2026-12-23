/**
 * Browser API client. Together with the server-only proxy (services/proxy.ts) it is the
 * only code that calls `fetch`.
 *
 * Every call goes to the same-origin proxy at `/api/proxy/<path>` (ADR-011), never to the
 * backend directly, and never reads cookies. The proxy adds the access token from the
 * httpOnly cookie. "Retries once through /auth/refresh/ on 401" is performed by the proxy:
 * a 401 that reaches this client means the refresh already failed, so the browser is sent
 * to `/login`.
 */
import type { ApiErrorBody } from "@/types/api";

export const PROXY_PREFIX = "/api/proxy";
export const LOGIN_PATH = "/login";

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: Record<string, unknown> | unknown[];
  readonly requestId: string | null;

  constructor(args: {
    status: number;
    code: string;
    message: string;
    details: Record<string, unknown> | unknown[];
    requestId: string | null;
  }) {
    super(args.message);
    this.name = "ApiError";
    this.status = args.status;
    this.code = args.code;
    this.details = args.details;
    this.requestId = args.requestId;
  }
}

function isApiErrorBody(value: unknown): value is ApiErrorBody {
  if (!value || typeof value !== "object" || !("error" in value)) return false;
  const error = (value as { error: unknown }).error;
  if (!error || typeof error !== "object") return false;
  const e = error as Record<string, unknown>;
  return (
    typeof e.code === "string" &&
    typeof e.message === "string" &&
    (Array.isArray(e.details) || (typeof e.details === "object" && e.details !== null))
  );
}

/** Redirect hook, replaceable in tests. */
export const navigation = {
  redirectToLogin(): void {
    // A full page load is intended: it discards cached query data from the expired session.
    // This module is not a component, so useRouter() is not available here.
    // eslint-disable-next-line @next/next/no-location-assign-relative-destination
    window.location.assign(LOGIN_PATH);
  },
};

export interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  /** Query parameters; undefined values are skipped. */
  query?: Record<string, string | number | boolean | undefined>;
  /** JSON-serializable request body. */
  body?: unknown;
  idempotencyKey?: string;
  signal?: AbortSignal;
}

/** Build the proxy URL. `path` is relative to /api/v1/, e.g. "users/me/". */
export function proxyUrl(path: string, query?: RequestOptions["query"]): string {
  const clean = path.replace(/^\/+/, "").replace(/\/+$/, "");
  let url = `${PROXY_PREFIX}/${clean}`;
  if (query) {
    const params = new URLSearchParams();
    for (const [key, value] of Object.entries(query)) {
      if (value !== undefined) params.append(key, String(value));
    }
    const qs = params.toString();
    if (qs) url += `?${qs}`;
  }
  return url;
}

async function toApiError(response: Response): Promise<ApiError> {
  const requestId = response.headers.get("x-request-id");
  let parsed: unknown = null;
  try {
    parsed = JSON.parse(await response.text());
  } catch {
    parsed = null;
  }
  if (isApiErrorBody(parsed)) {
    return new ApiError({ status: response.status, ...parsed.error, requestId });
  }
  return new ApiError({
    status: response.status,
    code: "unexpected_response",
    message: `Request failed with status ${response.status}.`,
    details: {},
    requestId,
  });
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (options.body !== undefined) headers["Content-Type"] = "application/json";
  if (options.idempotencyKey) headers["Idempotency-Key"] = options.idempotencyKey;

  const response = await fetch(proxyUrl(path, options.query), {
    method: options.method ?? "GET",
    headers,
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
    credentials: "same-origin",
    signal: options.signal,
  });

  if (!response.ok) {
    const error = await toApiError(response);
    if (response.status === 401) navigation.redirectToLogin();
    throw error;
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export const apiClient = {
  get: <T>(path: string, options: Omit<RequestOptions, "method" | "body"> = {}) =>
    apiRequest<T>(path, { ...options, method: "GET" }),
  post: <T>(path: string, body?: unknown, options: Omit<RequestOptions, "method" | "body"> = {}) =>
    apiRequest<T>(path, { ...options, method: "POST", body }),
};
