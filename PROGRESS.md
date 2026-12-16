# Atlas — build progress

_Claude updates this file at the end of every milestone and whenever it has to stop mid-task.
Start every new conversation with: "Read PROGRESS.md and continue."_

## Current milestone
M1 — Data model + S&P 500 universe (not started)

## Done
- **M0 (2026-12-15)**: monorepo with apps/web (Next 16, TS, Tailwind v4, shadcn, dark), apps/api (FastAPI,
  `/api/v1/health`, Vercel entrypoint `index.py`), collectors/ stub sharing `atlas_api`, CI (.github/workflows/ci.yml:
  web, api and collectors jobs), README, docs/DEPLOY.md, .env.example. Tests: web 8, api 4, collectors 3.
- **Live (deployed on Vercel Hobby, CI green):** web https://atlas-sp500.vercel.app/ ·
  API https://atlas-api-two-liart.vercel.app (health: `/api/v1/health`, docs: `/api/v1/docs`).

## In progress / exact next steps
- Then M1 (needs `DATABASE_URL` in `.env`).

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
