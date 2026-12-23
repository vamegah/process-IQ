import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, apiClient, navigation } from "@/services/apiClient";

let fetchMock: ReturnType<typeof vi.fn>;
let redirectSpy: ReturnType<typeof vi.spyOn>;

beforeEach(() => {
  fetchMock = vi.fn();
  vi.stubGlobal("fetch", fetchMock);
  redirectSpy = vi.spyOn(navigation, "redirectToLogin").mockImplementation(() => {});
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("apiClient", () => {
  it("calls the same-origin proxy and returns the JSON body", async () => {
    fetchMock.mockResolvedValueOnce(
      new Response(JSON.stringify({ id: "u1" }), { status: 200, headers: { "content-type": "application/json" } }),
    );
    const data = await apiClient.get<{ id: string }>("users/me/", { query: { site_id: "s1", empty: undefined } });
    expect(data).toEqual({ id: "u1" });
    expect(fetchMock.mock.calls[0][0]).toBe("/api/proxy/users/me?site_id=s1");
    const init = fetchMock.mock.calls[0][1] as RequestInit;
    expect(init.method).toBe("GET");
    expect((init.headers as Record<string, string>).Authorization).toBeUndefined();
  });

  it("sends JSON bodies and the Idempotency-Key on POST", async () => {
    fetchMock.mockResolvedValueOnce(new Response(JSON.stringify({ ok: true }), { status: 201 }));
    await apiClient.post("production/workstations/", { name: "WS-1" }, { idempotencyKey: "k-1" });
    const init = fetchMock.mock.calls[0][1] as RequestInit;
    expect(init.method).toBe("POST");
    expect(init.body).toBe(JSON.stringify({ name: "WS-1" }));
    const headers = init.headers as Record<string, string>;
    expect(headers["Idempotency-Key"]).toBe("k-1");
    expect(headers["Content-Type"]).toBe("application/json");
  });

  it("maps a Controlled_Error_Response to a typed ApiError", async () => {
    const body = { error: { code: "validation_error", message: "Invalid input.", details: { name: ["Required."] } } };
    fetchMock.mockResolvedValueOnce(
      new Response(JSON.stringify(body), { status: 400, headers: { "x-request-id": "req-9" } }),
    );
    const error = await apiClient.get("sites/").catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({
      status: 400,
      code: "validation_error",
      message: "Invalid input.",
      details: { name: ["Required."] },
      requestId: "req-9",
    });
    expect(redirectSpy).not.toHaveBeenCalled();
  });

  it("falls back to a generic ApiError for a non-JSON error body", async () => {
    fetchMock.mockResolvedValueOnce(new Response("<html>Bad gateway</html>", { status: 502 }));
    const error = await apiClient.get("sites/").catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 502, code: "unexpected_response", details: {}, requestId: null });
  });

  it("redirects to /login on a final 401", async () => {
    const body = { error: { code: "not_authenticated", message: "Authentication required.", details: {} } };
    fetchMock.mockResolvedValueOnce(new Response(JSON.stringify(body), { status: 401 }));
    const error = await apiClient.get("users/me/").catch((e: unknown) => e);
    expect(error).toMatchObject({ status: 401, code: "not_authenticated" });
    expect(redirectSpy).toHaveBeenCalledTimes(1);
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });
});
