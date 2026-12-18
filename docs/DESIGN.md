# Atlas design system

How the Atlas UI looks and behaves, as built. The original spec and its reasoning are in
[DESIGN_NOTES.md](DESIGN_NOTES.md). Screenshots: [docs/screenshots/](screenshots/).

| Dark (default) | Light |
|---|---|
| ![Company page, dark](screenshots/company-dark.png) | ![Company page, light](screenshots/company-light.png) |
| ![Home page, dark](screenshots/home-dark.png) | ![Home page, light](screenshots/home-light.png) |

## Principles

1. **Data first.** Every page should answer its main question at a glance. On the company page that
   question is "what's the price and how did it move?", so the close and the daily change sit next to
   the name, before the chart.
2. **Honest timing.** Atlas data is never real-time, and the UI says so wherever a number appears: the
   price headline ("Close, Dec 15, 2026 · end-of-day, not real-time"), the chart label and the search
   dropdown footer. Later milestones follow the same rule for filing and disclosure dates.
3. **Color never works alone.** Gains and losses always pair color with ▲/▼, plus a spoken word for
   screen readers ("down 3.56%"). Missing data shows "—", never a misleading 0.
4. **Gold means "you are here".** The Atlas gold is reserved for focus, selection and the brand. It
   never encodes data, so it can't be confused with a series or a signal.
5. **Restraint.** This is a tool (Operate mode): familiar patterns (combobox, tabs, candlesticks),
   quiet surfaces, no decorative effects.

## Tokens

All colors live in one place, `apps/web/src/app/globals.css`: light values in `:root`, dark in `.dark`.
They're exposed to Tailwind as `bg-background`, `bg-card`, `text-muted-foreground`, `ring-brand`,
`text-gain`, `text-loss` and so on. Components never hard-code colors. The chart reads the same CSS
variables at runtime.

| Token | Dark | Light | Role |
|---|---|---|---|
| `--background` | `#0B1220` | `#F6F8FB` | page |
| `--card`, `--popover` | `#131C2E` | `#FFFFFF` | surfaces: cards, dropdown, chart panel |
| `--muted`, `--accent` | `#1A2539` | `#F2F5F9` | hover and selected tint |
| `--border`, `--input` | `#23304A` | `#E2E7EF` | dividers, outlines (decorative) |
| `--foreground` | `#E8EDF5` | `#0E1626` | text, prices |
| `--muted-foreground` | `#8A97AD` | `#5B6577` | labels, secondary text, axis text |
| `--brand`, `--ring` | `#F2B84B` | `#95670F` | focus rings, selection outline, brand |
| `--gain` | `#22C38E` | `#0B8057` | up moves (with ▲) |
| `--loss` | `#F0616D` | `#CD3846` | down moves (with ▼) |
| `--chart-grid` | `#182237` | `#EDF1F6` | chart gridlines |

### Contrast (WCAG 2.x)

Worst case across background, surface and the selected tint. Normal text needs 4.5:1. UI parts
(focus rings, selection outline, chart marks) need 3:1.

| | Dark | Light |
|---|---|---|
| text | 13.06 | 16.08 |
| muted | 5.20 | 5.23 |
| gain | 6.77 | 4.53 |
| loss | 4.85 | 4.52 |
| gold outline on surface / tint | 9.51 / 8.58 | 4.97 / 4.55 |

The light tint is `#F2F5F9` rather than a darker grey because a darker one pushes gain and loss text in
a selected search row below 4.5:1.

## Typography

- **Geist Sans** for everything, **Geist Mono** only for tickers, which are identifiers and should
  scan like codes.
- All prices, percentages and volumes use **tabular figures** (`tabular-nums`), so digits line up and
  don't jitter as the crosshair moves.
- Scale: page title and price headline `text-3xl` semibold; body `text-sm`/`text-base`; metadata and
  chart labels `text-xs` muted. Wrapping metadata lines use `text-pretty`, so a lone word doesn't end
  up on its own line.

## Components

**Header.** Wordmark, search and theme toggle in a sticky bar with a translucent background. On the
home page the header search hides, because the page has its own large one.

**Home.** A centered landing section: the Atlas name, a one-line description, and the search box at
its large size (`<SearchBox size="lg">`, 48px tall). Below it, quick links to six popular tickers
(NVDA, AAPL, MSFT, AMZN, GOOGL, META). Each shows the last close and the ▲/▼ daily change, under a
"Closes as of … · end-of-day, not real-time" line. Quotes are fetched at request time and cached for an
hour, never at build time. If the API is down, the links still render, with "—".

**Footer.** The data disclaimer (end-of-day, non-commercial, not investment advice) and a small API
status indicator: a dot plus "API: ok" or "API: unreachable".

**Search (combobox).** ARIA combobox: `aria-activedescendant`, ↑/↓ wrap around, Enter opens, Esc closes,
click works. The input *displays* uppercase (CSS only; the value and matching stay case-insensitive).
Suggestions start at one character.
- Each row shows the ticker (mono), the company name (truncated) and the daily % change.
- Ranking: exact ticker, then ticker prefix, then name match. Ties go to the security with the larger
  latest dollar volume, so "NV" lists NVDA before NVR.
- A footer dates the change ("Daily change to the close of Dec 15, 2026 · not real-time").
- No matches, or a failed request, show a status message instead of an empty box.

![Search dropdown](screenshots/search-dark.png)

**Price headline.** Last close (large, tabular), ▲/▼ change, and the close date with "end-of-day, not
real-time".

**Chart.** TradingView Lightweight Charts v5.
- Split-adjusted candlesticks, with volume in its own pane so volume never sits next to price labels.
- Range buttons 1M/6M/1Y/2Y slice one 2-year response on the client.
- A legend row shows date, O/H/L/C, change and volume for the hovered bar, or the latest bar when not
  hovering.
- Axis ticks read year, month or "Mar 3".
- The chart recolors live when the theme changes, and keeps the visible range when the window is resized.
- The TradingView attribution logo stays on (licence requirement).
- **Drag to measure.** Press and drag across the chart (or tap two points on touch) to select a date
  range. The range is shaded in gold, which here means a selection, never data. A floating summary shows
  start → end, the $ and % change from split-adjusted closes (▲/▼ in gain/loss colors), trading days,
  and the highest high / lowest low.
  - Esc, a click outside the chart, a plain click on it, or a range button clears it.
  - The result is announced once to screen readers.
  - The chart doesn't pan or zoom by drag or wheel, so a drag always means "measure". The range buttons
    are the navigation.
  - Logic lives in `src/lib/measure.ts` (`measureRange`, `measureReducer`), tested without a canvas.

![Drag to measure, dark](screenshots/measure-dark.png)

**Tabs.** Overview plus later sections (Financials, Earnings, Insiders, Ownership, Government, News).
Unbuilt tabs say "Planned." and describe what's coming. On narrow screens the tab row scrolls sideways
instead of wrapping.

**Selected state.** One treatment everywhere: the tint plus a 1px gold inset outline (`SELECTED` in
`src/lib/ui.ts`). Search rows, range buttons and tabs all use it. There are no side-stripe accents.

**Focus.** Visible focus uses the gold outline (`outline-ring`), which passes 3:1 in both themes.

## Themes

- **First visit:** follows `prefers-color-scheme`. Dark when the system gives no signal or when there's
  no JavaScript.
- **Toggle:** the sun/moon button in the header. The choice is remembered in localStorage
  (`atlas-theme`), and a remembered choice beats the system setting. With no remembered choice, the page
  follows system changes live.
- **No flash:** an inline script in `<head>` (`THEME_INIT_SCRIPT`, `src/lib/theme.ts`) sets the class
  before first paint. `<html>` has `suppressHydrationWarning` because its class can differ from the
  server render.
- **Tests:** `src/lib/theme.test.ts` and `src/components/theme-toggle.test.tsx`.

## Not yet done (from the design critique, 2026-12-18)

Fixed in this pass:
- price headline
- chart legend and volume pane
- search ranking
- dated, empty and error search states
- one shared selected style
- the stray axis label
- home page: now a landing section with search and popular tickers; API status moved to the footer
- tab overflow on mobile
- light-theme contrast of the selection outline and tint

Still open, in rough priority order:
- The chart is `role="img"` with no text alternative. Add a summary (range, start → end, high/low) and
  a hidden data table.
- Tab and range aren't in the URL, so back, refresh and share lose them. Sync them to `?tab=&range=`.
- Terms like CIK and "split-adjusted" are explained only on hover. Add an "About the data" page covering
  sources, delays and adjustments.
- Keyboard shortcut (`/` or ⌘K) to focus search, and recent companies on an empty query.
- Range buttons are 32px tall. Use 44px targets on touch screens.
