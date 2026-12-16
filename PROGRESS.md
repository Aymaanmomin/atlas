# Atlas — build progress

_Claude updates this file at the end of every milestone and whenever it has to stop mid-task.
Start every new conversation with: "Read PROGRESS.md and continue."_

## Current milestone
M1 — Data model + S&P 500 universe (not started)

## Done
- **M0 (2026-12-15)**: monorepo with apps/web (Next 16, TS, Tailwind v4, shadcn, dark), apps/api (FastAPI,
  `/api/v1/health`, Vercel entrypoint `index.py`), collectors/ stub sharing `atlas_api`, CI (.github/workflows/ci.yml:
  web, api and collectors jobs), README, docs/DEPLOY.md, .env.example. Tests: web 8, api 4, collectors 3.

## In progress / exact next steps
- Human: move `atlas-kit/.env` to the repo root (`mv atlas-kit/.env .env && rmdir atlas-kit`).
- Human: push, confirm CI is green, follow docs/DEPLOY.md.
- Then M1 (needs `DATABASE_URL` in `.env`).

## Known issues / blockers
- Another local Python process was listening on 127.0.0.1:8000 during M0. If the page says "API: unreachable"
  locally, see the README note on using another port.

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
