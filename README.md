# Atlas

Financial intelligence for the **S&P 500**: SEC filings, insider trades, institutional holdings and federal
contracts on one point-in-time timeline. A portfolio project built on a $0/month stack.

> Status: **M2 done (prices, search, company page, chart) + design pass.** See [PROGRESS.md](PROGRESS.md) and [docs/BUILD_PLAN.md](docs/BUILD_PLAN.md).

![Atlas company page (dark theme)](docs/screenshots/company-dark.png)

Design system (tokens, light/dark themes, components): [docs/DESIGN.md](docs/DESIGN.md).

**Live:** web: <https://atlas-sp500.vercel.app/> · API: <https://atlas-api-two-liart.vercel.app/api/v1/health> ([docs](https://atlas-api-two-liart.vercel.app/api/v1/docs))

## Architecture

```
 Browser ──> apps/web (Next.js on Vercel) ──server-side fetch──> apps/api (FastAPI on Vercel Python functions)
                                                                      │
 GitHub Actions cron ──> collectors/ (Python, shares atlas_api) ──────┴──> Supabase Postgres
```

- **apps/web**: Next.js App Router, TypeScript, Tailwind v4, shadcn/ui, dark mode. Types for API responses are
  generated from the API's OpenAPI schema (`npm run gen:api`).
- **apps/api**: FastAPI + Pydantic v2, read-only, everything under `/api/v1`. Deployed as a Vercel Python function
  (`index.py` is the entrypoint).
- **collectors/**: scheduled batch jobs (`uv run python -m collectors.<name> [--backfill]`) run by GitHub Actions.
  They depend on `apps/api` as an editable path dependency so models live in one place.
- No always-on servers, no Docker, no paid services.

## Prerequisites

Node.js 22+, Python 3.12 (uv installs it automatically), [uv](https://docs.astral.sh/uv/).

## Local development

```bash
cp .env.example .env            # fill in values as milestones need them

# Terminal 1 — API on http://localhost:8010 (docs at /api/v1/docs)
cd apps/api
uv sync
uv run fastapi dev index.py --port 8010

# Terminal 2 — web on http://localhost:3000
cd apps/web
npm install
npm run dev
```

The web app finds the API through `API_BASE_URL`. Locally that's `http://127.0.0.1:8010`, set in
`apps/web/.env.local` (gitignored). We use 8010 because port 8000 is often taken by other projects; the code's
fallback is `http://localhost:8000`. The home page should read **API: ok**.

Collectors (from the repo root):

```bash
uv sync
uv run python -m collectors.hello --backfill
```

## Database

Postgres on Supabase (free tier), schema managed by Alembic only. `DATABASE_URL` in `.env` points at
**atlas-dev** (see `.env.example` for the pooler URL format).

```bash
cd apps/api && uv run alembic upgrade head        # create/upgrade tables
uv run python -m collectors.universe --dry-run    # from repo root: fetch + map + report, then roll back
uv run python -m collectors.universe              # load S&P 500 companies, membership, tickers
uv run python -m collectors.prices --backfill     # ~2 years of daily bars (~2 h at 5 req/min; resumable)
uv run python -m collectors.prices                # incremental: last few days up to yesterday (ET)
```

Scheduled in production by `.github/workflows/collect-prices.yml` (nightly, after midnight ET) and
`collect-universe.yml` (weekly).

## API

Read-only, under `/api/v1` (interactive docs at `/api/v1/docs`):

| Endpoint | Returns |
|---|---|
| `GET /health` | status, version |
| `GET /search?q=nvda` | current S&P 500 securities by ticker or name |
| `GET /companies/{ticker}` | company (CIK, sector, share classes, latest trade date) |
| `GET /companies/{ticker}/prices?range=1M\|6M\|1Y\|2Y` | split-adjusted daily bars and `as_of` (end of day, never real time) |

Core tables: `companies` (PK = SEC CIK), `ticker_history`, `sp500_membership`, `source_documents`
(URL + sha256, never the raw bytes), `events` (separate event, transaction and disclosure dates;
amendments supersede rather than overwrite), `daily_prices` (raw bars) and `stock_splits` (applied
when prices are read). Raw downloads go to `data/raw/` (gitignored).

## Checks (same as CI)

```bash
cd apps/web && npm run lint && npm run typecheck && npm test -- --run
cd apps/api && uv run ruff check . && uv run ruff format --check . && uv run mypy . && uv run pytest -q
uv run ruff check . && uv run ruff format --check . && uv run mypy collectors && uv run pytest -q  # collectors (repo root)
```

After changing an API response model:

```bash
cd apps/api && uv run python -m scripts.export_openapi   # updates apps/api/openapi.json
cd apps/web && npm run gen:api                           # updates src/lib/api-types.ts
```

CI fails if either file is stale.

Database tests run on in-memory SQLite by default. Set `TEST_DATABASE_URL` to a **throwaway** Postgres to
also run them there (CI does this with Postgres 17). The tests drop and create tables in that database.

## Layout

```
apps/web/          Next.js frontend
apps/api/          FastAPI backend (atlas_api package, index.py Vercel entrypoint, openapi.json)
collectors/        scheduled data collectors + tests/fixtures
.github/workflows/ CI (and, from M2, collect-*.yml schedules)
docs/              PRD, build plan, decisions, deploy guide, design system
```

## Deploying

See [docs/DEPLOY.md](docs/DEPLOY.md) — two Vercel Hobby projects from this one repo.
