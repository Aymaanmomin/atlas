import { NextResponse, type NextRequest } from "next/server";

import { fetchJson, searchPath, type SearchResult } from "@/lib/api";

/**
 * Same-origin proxy for the search box: the browser never needs the API's URL and the API needs no
 * CORS. Responses are cached by the CDN like the API's (end-of-day data).
 */
export async function GET(request: NextRequest) {
  const q = (request.nextUrl.searchParams.get("q") ?? "").trim().slice(0, 40);
  if (!q) return NextResponse.json([]);
  try {
    const results = (await fetchJson<SearchResult[]>(searchPath(q))) ?? [];
    return NextResponse.json(results, {
      headers: { "Cache-Control": "public, s-maxage=3600, stale-while-revalidate=86400" },
    });
  } catch {
    return NextResponse.json({ error: "search unavailable" }, { status: 502 });
  }
}
