# Interview notes

Talking points for each milestone: what was built, the key design decisions, and why.
Details and the full decision log are in [DECISIONS.md](DECISIONS.md).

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
