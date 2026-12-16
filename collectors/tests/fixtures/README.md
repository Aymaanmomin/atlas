# Test fixtures

Tests never touch the network. Each fixture says where it came from.

| File | Origin |
|---|---|
| `wikipedia_sp500_parse.json` | **Recorded** MediaWiki `action=parse` response for *List of S&P 500 companies* (revision 1390039731, 2026-12-15), trimmed to the `#constituents` table. |
| `sec_company_tickers_sample.json` | **Hand-built** in the exact shape of SEC `company_tickers.json` (13 entries). CIKs copied from the recorded Wikipedia revision. Includes dual-class issuers (GOOGL/GOOG, FOXA/FOX, NWSA/NWS), dash tickers (BRK-B, BF-B) and a non-S&P company (GME). Replace with a trimmed recording once a real run has saved `data/raw/sec_company_tickers/*.json`. |
