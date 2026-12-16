import type { components } from "@/lib/api-types";

export type HealthResponse = components["schemas"]["HealthResponse"];

export type ApiHealth =
  | { state: "ok"; version: string }
  | { state: "unreachable"; reason: string };

const DEFAULT_API_BASE_URL = "http://localhost:8000";
const TIMEOUT_MS = 3000;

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
