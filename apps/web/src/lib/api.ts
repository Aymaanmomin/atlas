import type { components } from "@/lib/api-types";

export type HealthResponse = components["schemas"]["HealthResponse"];
export type CompanyDetail = components["schemas"]["CompanyDetail"];
export type PriceSeries = components["schemas"]["PriceSeries"];
export type PriceBar = components["schemas"]["PriceBar"];
export type SearchResult = components["schemas"]["SearchResult"];

export type ApiHealth =
  | { state: "ok"; version: string }
  | { state: "unreachable"; reason: string };

const DEFAULT_API_BASE_URL = "http://localhost:8000";
const TIMEOUT_MS = 3000;
const DATA_TIMEOUT_MS = 10000;

/** Base URL of the Atlas API. Server-only: read at request time, never inlined into client bundles. */
export function apiBaseUrl(): string {
  return (process.env.API_BASE_URL ?? DEFAULT_API_BASE_URL).replace(/\/+$/, "");
}

/** Calls GET /api/v1/health. Never throws: a down or misbehaving API becomes `unreachable`. */
export async function getHealth(fetchImpl: typeof fetch = fetch): Promise<ApiHealth> {
  try {
    const res = await fetchImpl(`${apiBaseUrl()}/api/v1/health`, {
      cache: "no-store",
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    if (!res.ok) return { state: "unreachable", reason: `HTTP ${res.status}` };
    const body = (await res.json()) as Partial<HealthResponse>;
    if (body.status !== "ok") return { state: "unreachable", reason: "unexpected response" };
    return { state: "ok", version: body.version ?? "unknown" };
  } catch (err) {
    return { state: "unreachable", reason: err instanceof Error ? err.message : String(err) };
  }
}

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status?: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

/** GET a JSON resource. 404 -> null (the caller decides: e.g. notFound()); other failures throw. */
export async function fetchJson<T>(path: string, fetchImpl: typeof fetch = fetch): Promise<T | null> {
  const res = await fetchImpl(`${apiBaseUrl()}${path}`, {
    signal: AbortSignal.timeout(DATA_TIMEOUT_MS),
  });
  if (res.status === 404) return null;
  if (!res.ok) throw new ApiError(`GET ${path} failed: HTTP ${res.status}`, res.status);
  return (await res.json()) as T;
}

export const companyPath = (ticker: string) => `/api/v1/companies/${encodeURIComponent(ticker)}`;

export const pricesPath = (ticker: string) => `${companyPath(ticker)}/prices?range=2Y`;

export const searchPath = (q: string, limit = 8) =>
  `/api/v1/search?${new URLSearchParams({ q, limit: String(limit) })}`;
