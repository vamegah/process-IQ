// @vitest-environment node
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const cookieSet = vi.fn();
const redirectMock = vi.fn((url: string) => {
  throw new Error(`NEXT_REDIRECT:${url}`);
});
vi.mock("next/headers", () => ({ cookies: async () => ({ set: cookieSet }) }));
vi.mock("next/navigation", () => ({ redirect: (url: string) => redirectMock(url) }));

import { loginAction } from "@/app/login/actions";

const valid = { email: "user@example.com", password: "s3cret-pass" };
let fetchMock: ReturnType<typeof vi.fn>;

beforeEach(() => {
  process.env.API_BASE_URL = "http://backend.test:8000/api/v1/";
  fetchMock = vi.fn();
  vi.stubGlobal("fetch", fetchMock);
});
afterEach(() => {
  vi.unstubAllGlobals();
  vi.clearAllMocks();
});

describe("loginAction", () => {
  it("sets both httpOnly Secure SameSite=Strict cookies and redirects on 200", async () => {
    fetchMock.mockResolvedValue(new Response(JSON.stringify({ access: "A", refresh: "R" }), { status: 200 }));
    await expect(loginAction(valid)).rejects.toThrow("NEXT_REDIRECT:/dashboard");
    expect(fetchMock.mock.calls[0][0]).toBe("http://backend.test:8000/api/v1/auth/login/");
    const names = cookieSet.mock.calls.map((c) => c[0]);
    expect(names).toEqual(["piq_access", "piq_refresh"]);
    for (const call of cookieSet.mock.calls) {
      expect(call[2]).toMatchObject({ httpOnly: true, secure: true, sameSite: "strict", path: "/" });
    }
    expect(cookieSet.mock.calls[0][1]).toBe("A");
    expect(cookieSet.mock.calls[1][1]).toBe("R");
  });

  it("test_login_generic_error: returns the generic message on 401 and sets no cookies", async () => {
    fetchMock.mockResolvedValue(new Response(JSON.stringify({ error: { code: "invalid_credentials" } }), { status: 401 }));
    await expect(loginAction(valid)).resolves.toEqual({ error: "Invalid email or password." });
    expect(cookieSet).not.toHaveBeenCalled();
  });

  it("test_login_throttled: returns the throttle message with Retry-After on 429", async () => {
    fetchMock.mockResolvedValue(new Response("{}", { status: 429, headers: { "retry-after": "42" } }));
    const result = await loginAction(valid);
    expect(result.error).toContain("Too many sign-in attempts. Try again later.");
    expect(result.error).toContain("42");
    expect(cookieSet).not.toHaveBeenCalled();
  });

  it("returns the plain throttle message when Retry-After is absent or invalid", async () => {
    fetchMock.mockResolvedValue(new Response("{}", { status: 429, headers: { "retry-after": "soon" } }));
    await expect(loginAction(valid)).resolves.toEqual({ error: "Too many sign-in attempts. Try again later." });
  });

  it("returns the unavailable message on other statuses and network errors", async () => {
    fetchMock.mockResolvedValueOnce(new Response("{}", { status: 500 }));
    await expect(loginAction(valid)).resolves.toEqual({ error: "Sign-in is unavailable. Try again later." });
    fetchMock.mockRejectedValueOnce(new Error("boom"));
    await expect(loginAction(valid)).resolves.toEqual({ error: "Sign-in is unavailable. Try again later." });
    expect(cookieSet).not.toHaveBeenCalled();
  });

  it("rejects invalid input without calling fetch", async () => {
    await expect(loginAction({ email: "not-an-email", password: "x" })).resolves.toHaveProperty("error");
    await expect(loginAction({ email: "user@example.com", password: "" })).resolves.toHaveProperty("error");
    await expect(loginAction(undefined)).resolves.toHaveProperty("error");
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
