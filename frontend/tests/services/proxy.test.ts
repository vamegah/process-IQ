// @vitest-environment node
import { NextRequest } from "next/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { handleProxyRequest } from "@/services/proxy";
import { ACCESS_COOKIE, REFRESH_COOKIE } from "@/services/session";

const BASE = "http://backend.test:8000/api/v1";

function jsonResponse(status: number, body: unknown, headers: Record<string, string> = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json", ...headers },
  });
}

function makeRequest(url: string, init: { method?: string; body?: string; headers?: Record<string, string>; cookies?: Record<string, string> } = {}) {
  const headers = new Headers(init.headers);
  if (init.cookies) {
    headers.set("cookie", Object.entries(init.cookies).map(([k, v]) => `${k}=${v}`).join("; "));
  }
  return new NextRequest(new URL(url, "http://localhost:3000"), {
    method: init.method ?? "GET",
    body: init.body,
    headers,
  });
}

const unauthorized = { error: { code: "not_authenticated", message: "Token expired.", details: {} } };

let fetchMock: ReturnType<typeof vi.fn>;

beforeEach(() => {
  vi.stubEnv("API_BASE_URL", BASE);
  fetchMock = vi.fn();
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});

function calledUrl(i: number): string {
  return String(fetchMock.mock.calls[i][0]);
}
function calledInit(i: number): RequestInit {
  return fetchMock.mock.calls[i][1] as RequestInit;
}
function calledHeaders(i: number): Record<string, string> {
  return calledInit(i).headers as Record<string, string>;
}

describe("session proxy", () => {
  it("forwards to the configured backend with the Bearer header, query, body and allowed headers", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse(201, { id: "x" }, { "x-request-id": "req-1" }));
    const request = makeRequest("/api/proxy/production/workstations?site_id=s1", {
      method: "POST",
      body: JSON.stringify({ name: "WS-1" }),
      headers: { "content-type": "application/json", "idempotency-key": "k-1", "x-request-id": "req-1", "x-other": "no" },
      cookies: { [ACCESS_COOKIE]: "acc-1", [REFRESH_COOKIE]: "ref-1" },
    });

    const response = await handleProxyRequest(request, ["production", "workstations"]);

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(calledUrl(0)).toBe(`${BASE}/production/workstations/?site_id=s1`);
    expect(calledInit(0).method).toBe("POST");
    expect(calledInit(0).body).toBe(JSON.stringify({ name: "WS-1" }));
    const headers = calledHeaders(0);
    expect(headers.Authorization).toBe("Bearer acc-1");
    expect(headers["idempotency-key"]).toBe("k-1");
    expect(headers["x-request-id"]).toBe("req-1");
    expect(headers["x-other"]).toBeUndefined();
    expect(response.status).toBe(201);
    expect(await response.json()).toEqual({ id: "x" });
    expect(response.headers.get("x-request-id")).toBe("req-1");
    expect(response.headers.get("set-cookie")).toBeNull();
  });

  it("passes a backend error status and body through unchanged", async () => {
    const body = { error: { code: "permission_denied", message: "No.", details: {} } };
    fetchMock.mockResolvedValueOnce(jsonResponse(403, body));
    const response = await handleProxyRequest(
      makeRequest("/api/proxy/sites", { cookies: { [ACCESS_COOKIE]: "acc-1" } }),
      ["sites"],
    );
    expect(response.status).toBe(403);
    expect(await response.json()).toEqual(body);
  });

  it("refreshes once on a 401, rewrites the access cookie and retries the request once", async () => {
    fetchMock
      .mockResolvedValueOnce(jsonResponse(401, unauthorized))
      .mockResolvedValueOnce(jsonResponse(200, { access: "acc-2" }))
      .mockResolvedValueOnce(jsonResponse(200, { id: "u1" }));
    const request = makeRequest("/api/proxy/users/me", {
      cookies: { [ACCESS_COOKIE]: "acc-1", [REFRESH_COOKIE]: "ref-1" },
    });

    const response = await handleProxyRequest(request, ["users", "me"]);

    expect(fetchMock).toHaveBeenCalledTimes(3);
    expect(calledUrl(1)).toBe(`${BASE}/auth/refresh/`);
    expect(calledInit(1).method).toBe("POST");
    expect(calledInit(1).body).toBe(JSON.stringify({ refresh: "ref-1" }));
    expect(calledUrl(2)).toBe(`${BASE}/users/me/`);
    expect(calledHeaders(2).Authorization).toBe("Bearer acc-2");
    expect(response.status).toBe(200);
    const body = await response.text();
    expect(body).toBe(JSON.stringify({ id: "u1" }));
    expect(body).not.toContain("acc-2");

    const cookie = response.headers.get("set-cookie") ?? "";
    expect(cookie).toContain(`${ACCESS_COOKIE}=acc-2`);
    expect(cookie).toMatch(/HttpOnly/i);
    expect(cookie).toMatch(/Secure/i);
    expect(cookie).toMatch(/SameSite=strict/i);
    expect(cookie).toMatch(/Path=\//i);
  });

  it("does not refresh a second time when the retried request is also 401", async () => {
    fetchMock
      .mockResolvedValueOnce(jsonResponse(401, unauthorized))
      .mockResolvedValueOnce(jsonResponse(200, { access: "acc-2" }))
      .mockResolvedValueOnce(jsonResponse(401, unauthorized));
    const response = await handleProxyRequest(
      makeRequest("/api/proxy/users/me", { cookies: { [ACCESS_COOKIE]: "acc-1", [REFRESH_COOKIE]: "ref-1" } }),
      ["users", "me"],
    );
    expect(fetchMock).toHaveBeenCalledTimes(3);
    expect(response.status).toBe(401);
  });

  it("clears both cookies and returns the 401 Controlled_Error_Response when refresh fails", async () => {
    fetchMock
      .mockResolvedValueOnce(jsonResponse(401, unauthorized))
      .mockResolvedValueOnce(
        jsonResponse(401, { error: { code: "invalid_refresh_token", message: "Invalid or expired refresh token.", details: {} } }),
      );
    const response = await handleProxyRequest(
      makeRequest("/api/proxy/users/me", { cookies: { [ACCESS_COOKIE]: "acc-1", [REFRESH_COOKIE]: "ref-1" } }),
      ["users", "me"],
    );

    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(response.status).toBe(401);
    expect(await response.json()).toEqual(unauthorized);
    expect(response.cookies.get(ACCESS_COOKIE)?.value).toBe("");
    expect(response.cookies.get(REFRESH_COOKIE)?.value).toBe("");
    const cookie = response.headers.get("set-cookie") ?? "";
    expect(cookie).toMatch(/Max-Age=0/i);
    expect(cookie).not.toContain("ref-1");
  });

  it("returns 401 and clears cookies when there are no session cookies, without calling the backend", async () => {
    const response = await handleProxyRequest(makeRequest("/api/proxy/users/me"), ["users", "me"]);
    expect(fetchMock).not.toHaveBeenCalled();
    expect(response.status).toBe(401);
    const body = await response.json();
    expect(body.error.code).toBe("not_authenticated");
    expect(response.cookies.get(ACCESS_COOKIE)?.value).toBe("");
  });

  it.each([
    [["..", "admin"]],
    [["users", ".."]],
    [["."]],
    [["users%2F..", "x"]],
    [["a/b"]],
    [[]],
  ])("rejects unsafe path segments %j", async (segments) => {
    const response = await handleProxyRequest(
      makeRequest("/api/proxy/x", { cookies: { [ACCESS_COOKIE]: "acc-1" } }),
      segments,
    );
    expect(response.status).toBe(400);
    expect((await response.json()).error.code).toBe("bad_request");
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it.each([
    [["http:", "evil.example", "x"]],
    [["@evil.example"]],
    [["evil.example:80"]],
  ])("never forwards to another host for %j", async (segments) => {
    await handleProxyRequest(makeRequest("/api/proxy/x", { cookies: { [ACCESS_COOKIE]: "acc-1" } }), segments);
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("keeps the configured host for a host-like segment", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse(404, { error: { code: "not_found", message: "Not found.", details: {} } }));
    await handleProxyRequest(
      makeRequest("/api/proxy/evil.example", { cookies: { [ACCESS_COOKIE]: "acc-1" } }),
      ["evil.example"],
    );
    expect(new URL(calledUrl(0)).host).toBe("backend.test:8000");
    expect(calledUrl(0)).toBe(`${BASE}/evil.example/`);
  });

  it("does not proxy auth/login", async () => {
    const response = await handleProxyRequest(
      makeRequest("/api/proxy/auth/login", { method: "POST", body: "{}" }),
      ["auth", "login"],
    );
    expect(response.status).toBe(404);
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
