import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError, apiBaseUrl, companyPath, fetchJson, getHealth, searchPath } from "@/lib/api";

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

describe("fetchJson", () => {
  it("returns parsed JSON", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ cik: 1 }));
    await expect(fetchJson(companyPath("BRK.B"), fetchMock)).resolves.toEqual({ cik: 1 });
    expect(fetchMock.mock.calls[0][0]).toBe("http://localhost:8000/api/v1/companies/BRK.B");
  });

  it("maps 404 to null so pages can render not-found", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ detail: "Unknown ticker" }, 404));
    await expect(fetchJson("/x", fetchMock)).resolves.toBeNull();
  });

  it("throws on other failures", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({}, 503));
    await expect(fetchJson("/x", fetchMock)).rejects.toBeInstanceOf(ApiError);
  });

  it("encodes search queries", () => {
    expect(searchPath("s&p 500")).toBe("/api/v1/search?q=s%26p+500&limit=8");
  });
});
