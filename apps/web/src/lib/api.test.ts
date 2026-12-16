import { afterEach, describe, expect, it, vi } from "vitest";

import { apiBaseUrl, getHealth } from "@/lib/api";

const jsonResponse = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });

afterEach(() => vi.unstubAllEnvs());

describe("apiBaseUrl", () => {
  it("defaults to the local API", () => {
    vi.stubEnv("API_BASE_URL", undefined);
    expect(apiBaseUrl()).toBe("http://localhost:8000");
  });

  it("uses API_BASE_URL without a trailing slash", () => {
    vi.stubEnv("API_BASE_URL", "https://atlas-api.vercel.app/");
    expect(apiBaseUrl()).toBe("https://atlas-api.vercel.app");
  });
});

describe("getHealth", () => {
  it("returns ok and calls the versioned endpoint", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ status: "ok", version: "0.1.0", env: "test" }));
    await expect(getHealth(fetchMock)).resolves.toEqual({ state: "ok", version: "0.1.0" });
    expect(fetchMock.mock.calls[0][0]).toBe("http://localhost:8000/api/v1/health");
  });

  it("is unreachable on a non-200 response", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ detail: "boom" }, 500));
    await expect(getHealth(fetchMock)).resolves.toEqual({ state: "unreachable", reason: "HTTP 500" });
  });

  it("is unreachable on an unexpected body", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ status: "degraded" }));
    await expect(getHealth(fetchMock)).resolves.toMatchObject({ state: "unreachable" });
  });

  it("is unreachable on a network error instead of throwing", async () => {
    const fetchMock = vi.fn().mockRejectedValue(new TypeError("fetch failed"));
    await expect(getHealth(fetchMock)).resolves.toEqual({ state: "unreachable", reason: "fetch failed" });
  });
});
