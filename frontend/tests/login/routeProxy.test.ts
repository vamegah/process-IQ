// @vitest-environment node
import { NextRequest } from "next/server";
import { describe, expect, it } from "vitest";
import { config, proxy } from "@/proxy";

function req(path: string, cookies: Record<string, string> = {}) {
  const headers = new Headers();
  const cookie = Object.entries(cookies).map(([k, v]) => `${k}=${v}`).join("; ");
  if (cookie) headers.set("cookie", cookie);
  return new NextRequest(new URL(path, "http://localhost:3000"), { headers });
}

const redirectsToLogin = (res: Response) =>
  res.status === 307 && new URL(res.headers.get("location") ?? "").pathname === "/login";

describe("route proxy", () => {
  it("redirects to /login with no cookies", () => {
    expect(redirectsToLogin(proxy(req("/dashboard")))).toBe(true);
  });
  it("passes with an access cookie", () => {
    const res = proxy(req("/dashboard", { piq_access: "a" }));
    expect(res.headers.get("x-middleware-next")).toBe("1");
  });
  it("passes with only a refresh cookie", () => {
    const res = proxy(req("/dashboard", { piq_refresh: "r" }));
    expect(res.headers.get("x-middleware-next")).toBe("1");
  });
  it("does not block /login or /api/proxy paths", () => {
    expect(proxy(req("/login")).headers.get("x-middleware-next")).toBe("1");
    expect(proxy(req("/api/proxy/auth/me")).headers.get("x-middleware-next")).toBe("1");
  });
});

describe("matcher", () => {
  const regex = new RegExp(`^${config.matcher[0]}$`);
  it.each(["/", "/dashboard", "/admin/configuration", "/loginx"])("matches %s", (p) => {
    expect(regex.test(p)).toBe(true);
  });
  it.each(["/login", "/login/", "/api/proxy/sites", "/_next/static/a.js", "/_next/image", "/favicon.ico", "/next.svg"])(
    "excludes %s",
    (p) => {
      expect(regex.test(p)).toBe(false);
    },
  );
});
