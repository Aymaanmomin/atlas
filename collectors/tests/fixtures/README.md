# Test fixtures

Tests never touch the network. Each fixture says where it came from.

| File | Origin |
|---|---|
| `wikipedia_sp500_parse.json` | **Recorded** MediaWiki `action=parse` response for *List of S&P 500 companies* (revision 1390039731, 2026-12-15), trimmed to the `#constituents` table. |
| `sec_company_tickers_sp500.json` | **Recorded** SEC `company_tickers.json` (2026-12-16, 10,344 entries), trimmed to every entry whose CIK is in the recorded S&P 500 list (706, including preferred-share tickers such as BAC-PB) plus one non-S&P issuer (GME). Original order kept, keys renumbered. |
| `massive_grouped_daily_2026-12-15.json` | **Recorded** Massive grouped daily (`adjusted=false`) for 2026-12-15, trimmed from 12,800 results to the 503 S&P securities plus 5 others. Shows real quirks: fractional volume, `BRK.B` dot tickers. |
| `massive_splits_since_2024-12-14.json` | **Recorded** Massive `/stocks/v1/splits` page (3,304 results), trimmed to the 25 S&P rows plus 3 others. Includes spin-offs encoded as fractional forward splits (e.g. HON 1000→1061). |
| `massive_403_beyond_history.json` | **Recorded** free-plan 403 body for 2024-11-15 ("past historical entitlements"). |
