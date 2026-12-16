# Atlas — instructions for Claude

Atlas is a financial intelligence web app covering the **S&P 500**. It's a portfolio project built to show
fintech software-engineering skill, so correctness, tests and clear architecture matter more than feature count.

- Vision: `docs/PRD.md` (the long-term dream; **do not build beyond the current milestone**).
- What to build, in order: `docs/BUILD_PLAN.md`. This overrides the PRD wherever they differ.
- Current state: `PROGRESS.md`. **Read it first in every session.**

## Hard constraints

- **$0/month infrastructure.** Only free tiers: Vercel Hobby, Supabase Free (500 MB DB), GitHub Actions (public repo),
  Massive Stocks Basic, SEC/USAspending/FRED/Congress.gov public APIs, Gemini API free tier.
  Never add a paid service, a paid plan, or anything that needs a credit card. Ask me if you think one is required.
- **No always-on servers.** Web + API run serverless on Vercel. All data collection runs as scheduled
  GitHub Actions jobs. No Celery, no Redis, no Docker required for development.
- **Database budget: stay under 400 MB.** Don't store raw filings or article text in Postgres; store URL + sha256 +
  extracted fields. Check size (`SELECT pg_size_pretty(pg_database_size(current_database()))`) at the end of every
  data milestone and record it in PROGRESS.md.
- **Non-commercial.** No payments, no ads, no paywalls. Keep it that way.

## Working style (autonomy + saving usage)

- Work through the current milestone task by task without asking for confirmation on routine choices. Decide,
  log the decision in one line in `docs/DECISIONS.md`, keep going.
- Stop and ask only for: secrets/API keys, a change that's expensive to reverse, or a contradiction in the plan.
- Usage is limited (Claude Pro). Be efficient: read only the files you need, don't re-read files you just wrote,
  keep explanations short, don't print large files or logs back to me, prefer targeted tests over the full suite
  while iterating (run the full suite before each commit).
- After each task: run checks, fix failures yourself, then commit: `git add -A && git commit -m "M<n>: <what>"`.
- End of milestone: update `PROGRESS.md` (done / next / known issues / DB size), commit, and tell me in ≤5 lines
  what to check by hand.
- Never weaken or delete a test to make it pass. If the same failure happens 3 times, stop, write what you
  tried in PROGRESS.md, and ask.
- If you're about to run out of context or usage mid-task, first update PROGRESS.md with exact next steps.

## Checks

```bash
cd apps/web && npm run lint && npm run typecheck && npm test -- --run
cd apps/api && uv run ruff check . && uv run ruff format --check . && uv run mypy . && uv run pytest -q
uv run ruff check . && uv run ruff format --check . && uv run mypy collectors && uv run pytest -q   # collectors, repo root
```

## Stack (ask before changing)

- `apps/web`: Next.js (App Router) + TypeScript + Tailwind + shadcn/ui + TradingView Lightweight Charts. Dark mode first.
- `apps/api`: Python 3.12, FastAPI (deployed as Vercel Python functions), Pydantic v2, SQLAlchemy 2, Alembic.
  Read-only public API under `/api/v1`. Generate TypeScript types from the OpenAPI schema for the frontend.
- `collectors/`: Python package sharing models with `apps/api`; each collector runnable as
  `uv run python -m collectors.<name> [--backfill]`. Scheduled by `.github/workflows/collect-*.yml`.
- DB: Supabase Postgres (two free projects: `atlas-dev` for local work, `atlas-prod` for the deployed site).
  Migrations via Alembic only. Use Supabase as plain Postgres; no Supabase Auth (the app has no user accounts).
- AI: Gemini free tier, called **only from the nightly collector job**, never from user requests.
- Python deps with `uv`; Node deps with `npm`. Secrets in `.env` (never read or print it); every variable
  documented in `.env.example`. GitHub Actions secrets hold the same values for scheduled jobs.

## Data rules (non-negotiable)

- Canonical company key = SEC **CIK**. Ticker, name and share class are attributes that change over time.
- Every record stores `source_url` and `retrieved_at`. Every event stores `event_date`, `transaction_date`
  (nullable), `disclosure_date`, `retrieved_at` separately. The UI shows the reporting delay.
- Never present 13F, Form 4 or congressional data as real-time. 13F rows show quarter-end and filing date.
- Contracts: obligated amount and potential ceiling are separate fields; never add them together.
- "Connections" (e.g., politician on a committee + trade) are shown as facts, never as wrongdoing or causation.
- AI summaries use only stored records, cite record IDs, separate **Facts** from **Interpretation**, show
  generated-at time, and never invent numbers.
- Handle amended filings (4/A, 13F-HR/A) by superseding, not duplicating. Keep history for point-in-time queries.
- External API etiquette: SEC requires a `User-Agent` with contact email (`SEC_USER_AGENT`) and ≤10 requests/sec.
  Massive Basic: 5 requests/min, and a day's bars are only available after midnight ET. Gemini free tier:
  low requests/minute; throttle and only summarize companies with new events.
- Tests use recorded fixtures (`tests/fixtures/`); no live network calls in tests.
