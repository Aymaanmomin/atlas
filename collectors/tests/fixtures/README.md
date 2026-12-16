# Test fixtures

Tests never touch the network. Each fixture says where it came from.

| File | Origin |
|---|---|
| `wikipedia_sp500_parse.json` | **Recorded** MediaWiki `action=parse` response for *List of S&P 500 companies* (revision 1390039731, 2026-12-15), trimmed to the `#constituents` table. |
| `sec_company_tickers_sp500.json` | **Recorded** SEC `company_tickers.json` (2026-12-16, 10,344 entries), trimmed to every entry whose CIK is in the recorded S&P 500 list (706, including preferred-share tickers such as BAC-PB) plus one non-S&P issuer (GME). Original order kept, keys renumbered. |
