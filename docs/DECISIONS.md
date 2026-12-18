# Decisions

One line per decision: date, what, why.

- 2026-12-15: Removed the duplicate `atlas-kit/` folder from git; root files are canonical.
- 2026-12-15: Deploy as two Vercel projects (Root Directory `apps/api` and `apps/web`) from one repo, so each app builds and scales independently on Hobby.
- 2026-12-15: API uses Vercel zero-config FastAPI detection through `apps/api/index.py`, so no vercel.json is needed. Python 3.12 (Vercel's default).
- 2026-12-15: The web app calls the API from the server (Suspense plus `connection()` under Next 16 cacheComponents). The API URL stays server-side and M0 needs no CORS.
- 2026-12-15: `apps/api` is a standalone uv project with its own lock (simple Vercel install). The root `atlas-collectors` project depends on it as an editable path dependency, so models are shared.
- 2026-12-15: apps/api build backend is `uv_build`. The hatchling editable install produced no .pth, so the package wasn't importable from collectors.
- 2026-12-15: `openapi.json` is committed and TS types are generated from it with openapi-typescript. Tests and CI fail if either is stale.
- 2026-12-15: Added mypy (strict) to the API checks. Vitest + Testing Library for the web. Dropped @vitejs/plugin-react (peer conflict, and Vitest handles JSX itself).
- 2026-12-15: Accepted shadcn's `cn` npm package (maintained by shadcn, no install scripts) in place of clsx + tailwind-merge.
- 2026-12-15: Dark mode is forced with `class="dark"` on `<html>`. No light theme or toggle until it's needed.
- 2026-12-16: S&P 500 constituents come from Wikipedia's "List of S&P 500 companies" (free, CC BY-SA, has GICS sector/sub-industry, date added and CIK). Fetched with the MediaWiki parse API and pinned to a revision, so `source_url` is a permanent link to the exact data used.
- 2026-12-16: companies has one row per CIK (~500), and sp500_membership/ticker_history one per listed security (~503). CLAUDE.md's CIK rule wins over BUILD_PLAN's "~503 companies".
- 2026-12-16: CIK mapping: SEC company_tickers.json by normalized ticker is authoritative. Wikipedia's CIK column is a cross-check (conflicts are reported) and a fallback only when SEC lacks the ticker but knows the CIK. Unmapped rows are reported and never loaded.
- 2026-12-16: Tickers are stored in dot form (BRK.B) and converted to dash form (BRK-B) only for SEC lookups.
- 2026-12-16: Primary ticker of a dual-class issuer = lowest share class (GOOGL, FOXA, NWSA).
- 2026-12-16: History is kept by closing rows (valid_to/removed_date), never deleting. A 1-for-1 ticker swap within a CIK is treated as a rename (membership kept). `valid_from` is the first date observed, not the true listing date.
- 2026-12-16: Events: amendments insert a new row with `supersedes_id` (unique, so supersession forms a chain); `(type, external_id)` is the idempotency key for every future collector.
- 2026-12-16: Collector safety rails: abort without writing if constituents fall outside 490-520, the SEC file has fewer than 5,000 entries, or more than 10 rows fail to map.
- 2026-12-16: Tests run on in-memory SQLite (models and migration are dialect-portable) and also on Postgres 17 in CI via a service container (TEST_DATABASE_URL). Locally, `pgserver` (pip-installable Postgres) can stand in, with no Docker.
- 2026-12-16: Wikipedia requests use a generic User-Agent (no personal email). SEC requests use SEC_USER_AGENT, as SEC requires.
- 2026-12-16: Prices are stored raw (`adjusted=false`) with a separate `stock_splits` table, and split-adjusted when the API reads them. Stored rows never need rewriting when a new split happens. Dividends are not adjusted for.
- 2026-12-16: Massive encodes spin-off price adjustments as fractional "forward splits" (e.g. HON 1000->1061). We apply them like splits, so charts stay continuous, and store `adjustment_type`. Volume near those dates is approximate.
- 2026-12-16: `daily_prices` PK is (ticker, trade_date) with a `company_cik` FK: each share class is its own series. Charts include earlier tickers of the same CIK and share class from `ticker_history`, so a rename keeps history. Limitation: the backfill only matches current tickers, so bars from before a rename inside the 2-year window are missed.
- 2026-12-16: Prices are NUMERIC(14,4) and volume BIGINT. JSON is parsed with `parse_float=Decimal`. The API returns numbers rounded to 4 dp after adjustment. Massive reports fractional volume (fractional-share trades); it is truncated to whole shares.
- 2026-12-16: The Massive key goes in the `Authorization: Bearer` header, never the URL. URLs are redacted before logging or storing. httpx's own request logging is silenced. Tests assert that the key never appears in logs or stored URLs.
- 2026-12-16: Massive pacing is 12.5 s per request, and a 429 waits at least 60 s (or Retry-After). A 403 is the free plan's 2-year boundary when the body says "past historical entitlements" or the date is 700+ days old: no retry, and the backfill stops. A 403 on a recent date fails loudly.
- 2026-12-16: The backfill walks newest-first, one transaction per day, skipping stored dates (resumable). The incremental run re-fetches 3 days back and upserts, to pick up late corrections. Never "today": bars arrive after midnight ET.
- 2026-12-16: DB engine uses NullPool and psycopg `prepare_threshold=None`. Serverless functions and batch jobs are short-lived, Supabase pools server-side, and it stays compatible with transaction-mode pooling.
- 2026-12-16: API responses for EOD data carry `Cache-Control: public, s-maxage=3600, stale-while-revalidate=86400`, so Vercel's CDN absorbs repeat traffic. The web app uses `'use cache'` + `cacheLife('hours')` for server fetches.
- 2026-12-16: The search box calls a same-origin Next.js route handler that proxies the API. No CORS, the API URL stays server-only, and no new Vercel env var is needed.
- 2026-12-16: The company page streams inside Suspense (Next 16 Cache Components), so an unknown ticker renders the not-found UI with HTTP 200 + noindex rather than a 404 status. Accepted trade-off.
- 2026-12-16: The chart fetches the 2Y series once and slices 1M/6M/1Y client-side. lightweight-charts v5 (Apache-2.0) keeps its required TradingView attribution logo on.
- 2026-12-16: Collect workflows run `alembic upgrade head` before collecting, so the prod schema follows main. They skip with a warning, instead of failing, until repo secrets are set.
- 2026-12-18: Design pass, light theme: accent #95670F, gain #0B8057, loss #CD3846 (nearest shades passing WCAG AA 4.5:1) replace the spec's light values everywhere, instead of separate text/graphic variants.
- 2026-12-18: Theme switching uses a ~10-line inline head script + localStorage (`atlas-theme`) instead of next-themes: no dependency, no flash, server render defaults to dark.
- 2026-12-18: Search results carry split-adjusted `last_close` and `change_pct` from each ticker's two latest bars (one extra window-function query), so a split between the days never reads as a crash.
