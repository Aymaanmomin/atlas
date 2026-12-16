# Atlas — build progress

_Claude updates this file at the end of every milestone and whenever it has to stop mid-task.
Start every new conversation with: "Read PROGRESS.md and continue."_

## Current milestone
M1 — Data model + S&P 500 universe: **code done, CI green; waiting on a working DATABASE_URL to load atlas-dev**

## Done
- **M0 (2026-12-15)**: monorepo with apps/web (Next 16, TS, Tailwind v4, shadcn, dark), apps/api (FastAPI,
  `/api/v1/health`, Vercel entrypoint `index.py`), collectors/ stub sharing `atlas_api`, CI (.github/workflows/ci.yml:
  web, api and collectors jobs), README, docs/DEPLOY.md, .env.example. Tests: web 8, api 4, collectors 3.
- **Live (deployed on Vercel Hobby, CI green):** web https://atlas-sp500.vercel.app/ ·
  API https://atlas-api-two-liart.vercel.app (health: `/api/v1/health`, docs: `/api/v1/docs`).

- **M1 code (2026-12-16)**: models + migration `0001` (companies, ticker_history, sp500_membership,
  source_documents, events), verified on Postgres (upgrade/check/downgrade) and SQLite. Collector
  `collectors.universe` (Wikipedia revision-pinned constituents -> SEC company_tickers.json -> CIK, with
  conflict/fallback/unmapped report and sanity aborts). CI runs DB tests on Postgres 17. Tests: api 8, collectors 49.

## In progress / exact next steps
1. Human: fix `DATABASE_URL` in `.env`. Supabase rejected login for user `postgres`; the session pooler
   needs `postgres.<project-ref>` (and a percent-encoded password). See `.env.example`.
2. Human: make sure `SEC_USER_AGENT` in `.env` includes a contact email.
3. `cd apps/api && uv run alembic upgrade head`
4. `uv run python -m collectors.universe --dry-run`, then without `--dry-run`. Expect ~503 securities ->
   ~500 companies, 0 unmapped.
5. Replace `collectors/tests/fixtures/sec_company_tickers_sample.json` with a trimmed recording from
   `data/raw/sec_company_tickers/` (S&P tickers only) and add a "all 503 map" test.
6. Record DB size below, then M1 is done.

## Known issues / blockers
- Local dev: the API runs on **port 8010** (`uv run fastapi dev index.py --port 8010`), because port 8000 is used
  by another project on this machine. The web app reaches it through `API_BASE_URL=http://127.0.0.1:8010` in
  `apps/web/.env.local`.

## Database size
- M0: n/a (no database yet). Budget 400 MB.

## Needs a human (keys, accounts, decisions)
- [ ] Supabase: create `atlas-dev` project → `DATABASE_URL` in `.env`
- [ ] Supabase: create `atlas-prod` project → GitHub Actions secret + Vercel env var (needed from M2)
- [ ] Massive Stocks Basic (free) → `MASSIVE_API_KEY` (needed from M2)
- [ ] SEC contact → `SEC_USER_AGENT="Atlas Portfolio Project your@email.com"` (needed from M3)
- [ ] Google AI Studio (free) → `GEMINI_API_KEY` (needed from M9)
- [ ] Congress.gov (free, api.data.gov) → `CONGRESS_API_KEY` (only for M12)

## Later (ideas parked outside the current milestone)
-
