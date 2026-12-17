# Atlas — build progress

_Claude updates this file at the end of every milestone and whenever it has to stop mid-task.
Start every new conversation with: "Read PROGRESS.md and continue."_

## Current milestone
M2: Prices, search, company page, chart. **Code done and CI green; atlas-dev backfill running; prod setup is a human step.**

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

## In progress / exact next steps
1. atlas-dev 2-year backfill (`uv run python -m collectors.prices --backfill`) is running locally. If it was
   interrupted, rerun the same command (it resumes). Then record row counts + DB size below.
2. Human: follow docs/DEPLOY.md section 4 (atlas-prod, GitHub secrets, run Collect universe, then Collect
   prices with Backfill, then DATABASE_URL on Vercel atlas-api and redeploy).
3. Then M2 is done. M3 next.
4. Next, before or alongside M3: design pass (themes, palette, search rows). Spec in docs/DESIGN_NOTES.md.
   It needs a decision first on 3 light-theme colors that fail WCAG AA for text (see the notes).

## Known issues / blockers
- Local dev: the API runs on **port 8010** (`uv run fastapi dev index.py --port 8010`), because port 8000 is used
  by another project on this machine. The web app reaches it through `API_BASE_URL=http://127.0.0.1:8010` in
  `apps/web/.env.local`.

## Database size
- M0: n/a (no database yet). Budget 400 MB.
- M1 (2026-12-16, atlas-dev): **12 MB** (mostly Postgres/Supabase baseline; universe tables are tiny).

## Needs a human (keys, accounts, decisions)
- [x] Supabase: create `atlas-dev` project → `DATABASE_URL` in `.env`
- [ ] Supabase: create `atlas-prod` project → GitHub Actions secret + Vercel env var (needed from M2)
- [ ] Massive Stocks Basic (free) → `MASSIVE_API_KEY` (needed from M2)
- [x] SEC contact → `SEC_USER_AGENT="Atlas Portfolio Project your@email.com"` (needed from M3)
- [ ] Google AI Studio (free) → `GEMINI_API_KEY` (needed from M9)
- [ ] Congress.gov (free, api.data.gov) → `CONGRESS_API_KEY` (only for M12)

## Later (ideas parked outside the current milestone)
-
