# Atlas — build progress

_Claude updates this file at the end of every milestone and whenever it has to stop mid-task.
Start every new conversation with: "Read PROGRESS.md and continue."_

## Current milestone
M2: Prices, search, company page, chart. **Done on atlas-dev; prod setup (DEPLOY.md section 4) is a human step.**

## Done
- **M0 (2026-12-15)**: monorepo with apps/web (Next 16, TS, Tailwind v4, shadcn, dark), apps/api (FastAPI,
  `/api/v1/health`, Vercel entrypoint `index.py`), collectors/ stub sharing `atlas_api`, CI (.github/workflows/ci.yml:
  web, api and collectors jobs), README, docs/DEPLOY.md, .env.example. Tests: web 8, api 4, collectors 3.
- **Live (deployed on Vercel Hobby, CI green):** web https://atlas-sp500.vercel.app/ ·
  API https://atlas-api-two-liart.vercel.app (health: `/api/v1/health`, docs: `/api/v1/docs`).
- **M1 (2026-12-16)**: models + migration `0001` (companies, ticker_history, sp500_membership,
  source_documents, events), verified on Postgres and SQLite. Collector `collectors.universe`
  (revision-pinned Wikipedia constituents -> SEC company_tickers.json -> CIK, with conflict/fallback/unmapped
  report and sanity aborts). **atlas-dev loaded: 503 constituents -> 500 companies, 503 memberships,
  503 ticker rows; 0 unmapped, 0 CIK conflicts** (Wikipedia revision 1390039731). Re-run is a no-op.
  CI runs DB tests on Postgres 17. Tests: api 8, collectors 50 (each DB test also runs on Postgres in CI).
- **M2 (2026-12-16)**: migration `0002` (daily_prices raw bars + stock_splits; split-adjusted on read).
  Collector `collectors.prices` (Massive grouped daily, 12.5 s spacing, resumable backfill, 403 past the
  entitlement = start of history, nightly incremental with a 3-day lookback). API `/search`,
  `/companies/{ticker}`, `/companies/{ticker}/prices`. Web: search combobox, company page with tabs,
  candlestick + volume chart (1M/6M/1Y/2Y). Workflows collect-prices (nightly) + collect-universe (weekly).
  **atlas-dev: 248,377 bars, 503 tickers, 2024-12-16 → 2026-12-15 (501 trading days, 21 closed days), 25 splits.**
- **Design pass (2026-12-18)**: central theme tokens (dark default + light, WCAG AA; light accent/gain/loss
  use the passing shades, option A), sun/moon toggle remembered in localStorage with no flash, theme-aware
  chart. Search: uppercase display, rows with split-adjusted daily % change (API `last_date`, `last_close`,
  `change_pct`), ties ranked by dollar volume, dated footer, empty/error states. Impeccable critique
  (23/40 before) → fixed price headline, chart legend + volume pane, unified selection, axis labels,
  mobile tabs. Spec: docs/DESIGN.md; screenshots in docs/screenshots/. Open items listed at the end of DESIGN.md.

## In progress / exact next steps
1. Human: follow docs/DEPLOY.md section 4 (atlas-prod, GitHub secrets, run Collect universe, then Collect
   prices with Backfill, then DATABASE_URL on Vercel atlas-api and redeploy).
2. M3 next.

## Known issues / blockers
- Local dev: the API runs on **port 8010** (`uv run fastapi dev index.py --port 8010`), because port 8000 is used
  by another project on this machine. The web app reaches it through `API_BASE_URL=http://127.0.0.1:8010` in
  `apps/web/.env.local`.
- Early in the 2-year window, 12 current S&P tickers have no bars (later IPOs, spin-offs or ticker renames
  not yet linked in ticker_history, e.g. XYZ was SQ, FISV was FI). Their charts start later. Linking pre-M1
  renames is a possible follow-up.
- A company page for an unknown ticker shows "Company not found" but returns HTTP 200 (streaming render).

## Database size
- M0: n/a (no database yet). Budget 400 MB.
- M1 (2026-12-16, atlas-dev): **12 MB** (mostly Postgres/Supabase baseline; universe tables are tiny).
- M2 (2026-12-16, atlas-dev): **88 MB** (daily_prices 76 MB incl. indexes; ~+38 MB/year at this rate).

## Needs a human (keys, accounts, decisions)
- [x] Supabase: create `atlas-dev` project → `DATABASE_URL` in `.env`
- [ ] Supabase: create `atlas-prod` project → GitHub Actions secret + Vercel env var (needed from M2)
- [x] Massive Stocks Basic (free) → `MASSIVE_API_KEY` (needed from M2; also add as GitHub secret)
- [x] SEC contact → `SEC_USER_AGENT="Atlas Portfolio Project your@email.com"` (needed from M3)
- [ ] Google AI Studio (free) → `GEMINI_API_KEY` (needed from M9)
- [ ] Congress.gov (free, api.data.gov) → `CONGRESS_API_KEY` (only for M12)

## Later (ideas parked outside the current milestone)
-
