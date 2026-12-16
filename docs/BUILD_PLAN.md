# Atlas — build plan (S&P 500 · $0/month · portfolio scope)

**What the finished project shows a fintech interviewer:** a real data pipeline over messy public financial
data (SEC filings, market data, government spending) with correct entity resolution, point-in-time history,
amended-filing handling, scheduled jobs, tests, CI, and a clean, fast UI on top.

**In scope:** all ~500 S&P 500 companies · 2 years of daily prices · SEC fundamentals (XBRL) · Form 4 insiders ·
13F holdings for ~30 well-known funds · federal contracts · 8-K corporate events · unified timeline with
chart overlays · nightly AI summaries · sector heatmap dashboard · simple screener.

**Out of scope for this version:** user accounts, payments, alerts, brokerage links, real-time prices,
licensed news, natural-language screener, mobile apps. (Watchlists live in the browser's localStorage.)

## How to run each milestone

1. Start a **new conversation** in the Claude panel (saves usage; old context is expensive).
2. Switch the mode to **Plan**. Paste the milestone prompt. Read the plan; push back on anything off-scope.
3. Switch the mode to **Auto** and say: `Approved. Build it.`
4. If you hit the usage limit, wait for the reset, start a new conversation, and say:
   `Read PROGRESS.md and continue.`
5. When Claude says the milestone is done, do the **You check** list. Paste any error or screenshot back to it.

Each milestone may take 1–3 usage windows on Claude Pro. That's normal.

---

## M0 — Skeleton, CI and first deploy

> Read CLAUDE.md and PROGRESS.md (skim docs/PRD.md only if needed). Build M0 from docs/BUILD_PLAN.md:
> monorepo with apps/web (Next.js + TS + Tailwind + shadcn, dark mode), apps/api (FastAPI + uv, /api/v1/health,
> configured to deploy as Vercel Python functions), collectors/ package stub, .env.example, lint/typecheck/test
> scripts in both apps, GitHub Actions CI running them on every push, and a README with local dev steps.
> Write docs/DEPLOY.md with the exact clicks I need to deploy web and api to Vercel Hobby. Commit as you go.

**You check:** `npm run dev` in apps/web shows a dark page reading "API: ok". CI is green on GitHub.
Follow DEPLOY.md and get the live vercel.app URL working.

## M1 — Data model + S&P 500 universe

> Build M1: SQLAlchemy models + Alembic migrations (against DATABASE_URL) for companies (CIK primary key,
> name, sector/industry, current ticker), ticker_history, s&p_membership (with added/removed dates),
> source_documents (url, sha256, retrieved_at), and a generic events table (company_id, type, event_date,
> transaction_date, disclosure_date, retrieved_at, source_document_id, supersedes_id, payload JSONB).
> Load current S&P 500 constituents from a free public source (record which in DECISIONS.md) and map each to
> its CIK via SEC company_tickers.json. Report any companies that failed to map. Tests with fixtures.

**You check:** in the Supabase dashboard's table editor, `companies` has ~503 rows (some companies have two
share classes) and the unmapped list is empty or explained.

## M2 — Prices, search, company page, chart

> Build M2: prices collector using Massive's grouped daily endpoint (one request returns every US stock for a
> date; keep only S&P 500 tickers). Backfill 2 years respecting 5 requests/min; nightly incremental run via
> .github/workflows/collect-prices.yml scheduled after midnight ET. Add API endpoints and the frontend:
> search box with keyboard navigation, company page with the tab layout (empty tabs OK), candlestick +
> volume chart with 1M/6M/1Y/2Y ranges, "end-of-day data as of <date>" label. Record DB size.

**You check:** search "nvda", open the page, chart loads with the date label. The GitHub Action runs
successfully when triggered by hand (Actions tab → Run workflow).

## M3 — Fundamentals and earnings from SEC XBRL

> Build M3: collector for SEC's companyfacts / frames XBRL APIs for all S&P 500 CIKs. Normalize revenue,
> net income, EPS, operating cash flow, debt, shares, and compute margins, growth, P/E (using M2 prices),
> keeping fiscal-period and filing-date so values are point-in-time correct. Financials tab with statements and
> trend charts; Earnings tab with quarter-over-quarter changes. Handle restatements.

**You check:** compare AAPL's last quarterly revenue and EPS to its 10-Q on sec.gov.

## M4 — Form 4 insider transactions

> Build M4: Form 4 collector (2-year backfill, then nightly using EDGAR daily indexes so only new filings are
> fetched). Parse XML, classify transaction codes (open-market buy/sell, award, option exercise, tax
> withholding, gift; flag 10b5-1 plans), handle 4/A amendments. Insiders tab with table and cluster detection
> (≥3 insiders buying within 30 days). Record DB size.

**You check:** pick 3 rows for one company and match them against the filings on sec.gov.

## M5 — 13F institutional holdings

> Build M5: 13F-HR collector for ~30 well-known filers (Berkshire, Bridgewater, Pershing Square, ARK,
> Renaissance, Citadel, Tiger Global, etc.; list in DECISIONS.md). Map CUSIPs to our companies (use SEC data
> and the free OpenFIGI API; document the matching strategy and match rate). Store only holdings in S&P 500
> companies. Quarter-over-quarter changes (new/added/reduced/exited), Ownership tab, fund profile pages.

**You check:** Berkshire's top holdings match its latest 13F on sec.gov.

## M6 — Federal contracts

> Build M6: USAspending collector for awards to S&P 500 companies and subsidiaries. Build a recipient→CIK
> alias table (UEI, parent recipient, manual overrides) and report the match rate. Obligated amount and
> ceiling stored separately. Government tab.

## M7 — 8-K corporate events

> Build M7: 8-K collector. Classify by Item number (1.01 material agreements/partnerships, 2.01 acquisitions,
> 2.02 earnings, 5.02 executive changes, etc.), extract a one-line description, link to the filing. News tab
> showing these events. No third-party news text.

## M8 — Unified timeline + chart overlays

> Build M8: Overview tab timeline merging all event types with filters; event markers on the price chart;
> toggle transaction date vs disclosure date; clicking a marker opens a side panel with details and source link.

**You check:** on a company with recent insider buys, markers appear on the right dates in both modes.

## M9 — Nightly AI summaries + connections

> Build M9: in the nightly workflow, call Gemini (free tier, throttled) only for companies with new events since
> their last summary. Output structured JSON: Facts (each citing event IDs) and Interpretation, stored with
> generated_at. Show it on Overview. Add a "Connected" panel from stored relationships (company↔agency,
> company↔fund, company↔counterparty from 8-Ks). Unit-test that summaries never contain numbers absent from
> their cited records.

## M10 — Home dashboard + screener

> Build M10: home page with S&P 500 sector heatmap (daily % change), top movers, recent insider clusters, new
> contracts, latest 13F changes, upcoming earnings (from history), and the newest AI summaries. Simple screener
> with structured filters (sector, market cap, revenue growth, insider buying, new contracts, fund ownership
> change) and URL-shareable filter state. Watchlists in localStorage.

## M11 — Polish for recruiters

> Build M11: data-quality checks job (stale data, failed collectors, match rates) that opens a GitHub issue on
> failure; freshness badges in the UI; mobile pass; Lighthouse ≥90; run /impeccable audit and fix findings;
> README with architecture diagram (Mermaid), data-flow explanation, screenshots, and "engineering challenges"
> section (CIK/CUSIP entity resolution, amendments, point-in-time data, rate limits on free tiers);
> docs/WRITEUP.md as a blog-style case study.

## M12 — Congressional trades (optional)

> Build M12: House and Senate periodic transaction report collectors, committee assignments from the
> unitedstates/congress-legislators dataset, Congress tab, politician pages, reporting-delay display, neutral
> "connection" wording per CLAUDE.md.
