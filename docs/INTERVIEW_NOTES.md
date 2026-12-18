# Interview notes

Talking points for each milestone: what was built, the key design decisions, and why.
Details and the full decision log are in [DECISIONS.md](DECISIONS.md).

## M0: Skeleton, CI and deploy

**What I built:** a monorepo with a Next.js frontend, a FastAPI backend and a package of Python data
collectors, all on free tiers with no always-on servers. Live at https://atlas-sp500.vercel.app/
(the API is at https://atlas-api-two-liart.vercel.app/api/v1/health).

**Deployment**
- Two Vercel projects from one repo, each with its own root folder (`apps/web`, `apps/api`), so either
  can be rebuilt and deployed without the other.
- The API runs as a serverless Python function. No Vercel config file is needed: Vercel detects FastAPI
  through `index.py`. All routes are versioned under `/api/v1`.

**Frontend calls the API from the server**
- Next.js fetches the health check on the server for each request and streams it into the page inside a
  Suspense boundary, so the static shell loads instantly.
- The API URL never reaches the browser, and no CORS setup is needed.

**Types can't drift**
- The API's OpenAPI schema is saved in the repo, and the frontend's TypeScript types are generated from it.
- A test fails if the saved schema is out of date, and CI fails if the generated types are.

**Errors are values**
- `getHealth()` never throws: a timeout, an error status or an unexpected reply all become
  "unreachable" with a reason. Tests cover each case with a mocked `fetch`, no network.

**Shared code without coupling deploys**
- The collectors depend on the API package as an editable path dependency, so database models live in
  one place. The API keeps its own lock file, which keeps its Vercel deploy simple.
- I found that the API's editable install was broken: it installed no `.pth` file, so the package
  couldn't be imported from other projects. I fixed it by switching the build backend to `uv_build`.

**CI**
- GitHub Actions runs three parallel jobs on every push: web, api and collectors. They cover lint,
  strict type checks (TypeScript and mypy), tests and a production build.

## M1: Data model and the S&P 500 universe

**What I built:** a Postgres schema (SQLAlchemy 2 + Alembic) and a pipeline that loads the current
S&P 500 and links each company to its SEC CIK. On the real data, all 503 listed securities mapped to
500 companies, with no unmatched rows and no CIK disagreements between sources. The database is 12 MB.

**Entity resolution**
- The CIK is the company key. Tickers, names and share classes change over time, so they are attributes.
  Alphabet, Fox and News Corp each have two share classes but one CIK, so 503 securities make 500 companies.
- SEC's `company_tickers.json` decides the CIK. Wikipedia's own CIK column is a cross-check: any
  disagreement is reported. If SEC hasn't caught up on a rename, Wikipedia's CIK is used as a fallback,
  but only if SEC knows that CIK. Anything that can't be matched is reported and never loaded.
- Tickers are normalized: Wikipedia writes `BRK.B`, SEC writes `BRK-B`. Atlas stores the dot form.
- SEC's file also lists preferred-share tickers (e.g. `BAC-PB`) under the same CIK as the common stock.
  Matching on the exact normalized ticker, and picking the primary ticker only from index members, keeps
  them from replacing `BAC`. For dual-class companies the primary ticker is the lowest share class (GOOGL).

**Reproducibility and provenance**
- Every row stores `source_url` and `retrieved_at`. Constituents are fetched through the MediaWiki API
  pinned to a page revision, so `source_url` is a permanent link to the exact data used.
- Fetched files are recorded as URL + sha256 fingerprint, never as raw text in the database. Fetching
  identical content again reuses the existing record.

**History instead of overwrites**
- A company leaving the index gets an end date (`removed_date`); nothing is deleted.
- A ticker change for the same company (FB → META) counts as a rename, not a removal.
- A recycled ticker passes to its new company, and the old owner stays on record in closed rows.
- Partial unique indexes guarantee at most one *open* row per ticker.

**Amended filings (ready for later milestones)**
- The `events` table keeps event, transaction and disclosure dates separately.
- An amendment adds a new row that points at the one it replaces (`supersedes_id`), so you can answer
  "what was known on date D?" A unique key per source record (`type`, `external_id`) makes re-runs
  idempotent: running a collector twice never creates duplicates.

**Safety and testing**
- The loader stops without writing anything if a source looks broken: a constituent count outside
  490–520, a truncated SEC file, or more than 10 unmatched rows.
- `--dry-run` runs the whole pipeline and then rolls back. That's how I caught a bug before it reached the
  database: the stored Wikipedia links had an unencoded `&` in "S&P".
- Tests use recorded data and never touch the network. They run on SQLite locally and on Postgres 17 in
  CI, and a test checks that the migration matches the models exactly.
- Each test file is labelled as recorded or hand-built, with its origin. I replaced the one hand-built
  file (SEC tickers) with a trimmed real recording as soon as one was available.

## M2: Prices, search, company page and chart

**What I built:** a nightly pipeline that loads end-of-day bars for every S&P 500 security from Massive
(free plan), a read-only API for search, company details and prices, and the first real UI: a
keyboard-navigable search box, a company page with tabs, and a candlestick + volume chart.

**Correct prices across splits**
- Bars are stored **raw**, and splits are kept in their own table and applied when the API reads data.
  If adjusted prices were stored, every new split would leave older rows on a different basis than newer
  ones. With raw bars, a split only adds one row.
- Real data surprise: Massive encodes spin-offs as fractional "forward splits" (Honeywell 1000→1061). I
  apply them so charts stay continuous, store the type, and document that volume near them is approximate.
- Money is never a float: `NUMERIC(14,4)` in Postgres, JSON parsed with `parse_float=Decimal`, adjustment
  math in `Decimal`, rounded to 4 dp only at the API boundary.

**Free-tier engineering**
- 5 requests/minute: one request every 12.5 s, and a 429 waits at least 60 s. The grouped daily endpoint
  returns every US stock for a date in one request, so 2 years is about 520 requests (about 2 hours), not
  250,000.
- The free plan serves 2 years. A 403 for an older date means "history starts here": no retry, and the
  backfill (which walks newest-first) stops. A 403 on a recent date is a real error, such as a bad key.
- Resumable: one transaction per day, skipping stored dates. The nightly run re-fetches 3 days and upserts
  to pick up corrections, and never asks for "today" (bars are published after midnight ET).

**Security detail**
- The API key goes in an `Authorization` header, never the URL. Otherwise HTTP logging would print it into
  public GitHub Actions logs. URLs are redacted before storing, and a test asserts the key never appears
  in logs or the database.

**Serving it fast for $0**
- EOD data changes once a night, so API responses carry CDN cache headers and the web app caches server
  fetches for an hour. Most traffic never reaches the database.
- No client-side connection pool (`NullPool`): serverless functions are short-lived and Supabase pools
  server-side.
- The search box calls a same-origin Next.js route that proxies the API: no CORS, and the API URL stays
  server-only.

**Testing**
- Recorded Massive responses (a real trading day, the splits feed, and the free plan's actual 403 body).
  The collector runs end to end against a mock transport with a fake clock: boundary stop, holiday,
  resume, idempotent re-run, dry run.
- API endpoints are tested on SQLite and Postgres, including LIKE-wildcard escaping in search and a
  rename keeping chart history. The web side has keyboard-navigation tests for the ARIA combobox.

## Design pass: themes, search rows, critique-driven fixes

**What I built:** a central token system with a dark default and a light theme, a theme toggle with no
flash, theme-aware charts, search rows showing split-adjusted daily % change, a landing page, and
docs/DESIGN.md. Then I ran a structured design critique and fixed its top findings.

**Accessibility as a hard constraint**
- I computed WCAG contrast for the palette before building. Three of the proposed light-theme colors
  failed AA for normal text (gold 3.5:1, green 3.3:1, red 4.45:1). I replaced them with the nearest
  shades that pass 4.5:1, instead of keeping separate "text" and "graphic" variants.
- I re-checked against every surface, not just the page background. The selected-row tint pushed
  green/red text back below 4.5:1, so I lightened the tint. The gold outline was 2.8:1 at 70% opacity, so
  I made it full strength. Measure the real combinations, not the palette in isolation.
- Gains and losses are never shown by color alone: ▲/▼ plus a screen-reader word ("down 3.56%").

**Theme switching without a flash (and without a dependency)**
- A tiny inline script in `<head>` runs before first paint: a remembered choice wins, otherwise the
  system setting, otherwise dark. The server always renders dark, and `suppressHydrationWarning` covers
  the class difference.
- The toggle reads the theme with `useSyncExternalStore` over a MutationObserver on `<html>`, so every
  component (the chart included) re-renders on a switch. The chart reads its colors from the same CSS
  variables, so there's one source of truth for both themes.

**Data honesty in the UI**
- Daily % change is split-adjusted on the server, using the same `split_adjust()` as the chart, so a
  split between the last two days doesn't show as a −90% crash. One window-function query
  (`row_number() over (partition by ticker …) <= 2`) fetches the two latest bars for all results.
- Every number carries its timing: "Close, Dec 15, 2026 · end-of-day, not real-time" on the headline,
  the chart, the search footer and the home page.

**Critique-driven fixes**
- Two independent reviews (heuristic design review + automated detector), 23/40 before fixes.
- **Search ranking bug:** "NV" opened NVR instead of NVDA. Ties now go to the higher latest-day dollar
  volume (close × volume), a free proxy for market cap, since we don't pay for fundamentals.
- **Chart:** volume moved to its own pane because it read as price next to the price axis. I added a
  crosshair legend (OHLC, change, volume). A stray "3" on the axis was the library labelling a day tick;
  a custom tick formatter fixed it.
- Added empty and error states to search. One shared "selected" style replaced three inconsistent ones.

**Testing and verification**
- Unit tests: theme resolution, the no-flash script, toggle persistence, the % change formatter, and
  search states. API tests include a split between the last two bars. Playwright screenshots of both
  themes at desktop and mobile sizes caught a tab-overflow bug the tests missed. The production build
  caught a Suspense requirement that the dev server didn't.
