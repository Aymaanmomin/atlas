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
