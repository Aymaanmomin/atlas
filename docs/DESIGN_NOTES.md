# Design notes: theme and search pass

Spec for the design pass. **Implemented 2026-12-18**; the system as built is described in
[DESIGN.md](DESIGN.md). Each section ends with notes on where the code changed.

## Palettes

Dark is the default when the system setting is unknown.

| Token | Dark | Light | Used for |
|---|---|---|---|
| background | `#0B1220` | `#F6F8FB` | page |
| surface | `#131C2E` | `#FFFFFF` | cards, popovers, chart panel |
| border | `#23304A` | `#E2E7EF` | dividers, card outlines |
| text | `#E8EDF5` | `#0E1626` | body text, prices |
| muted | `#8A97AD` | `#5B6577` | labels, secondary text, axis text |
| accent (Atlas gold) | `#F2B84B` | `#95670F` | **selection, focus and brand only** |
| gain | `#22C38E` | `#0B8057` | up moves, always with ▲ |
| loss | `#F0616D` | `#CD3846` | down moves, always with ▼ |

Rules:
- Gains and losses always pair color with ▲/▼, so meaning never depends on color alone.
- The accent is not used for data (no gold series, no gold buttons that aren't focus or selection).
- All prices and numbers use tabular figures (`font-variant-numeric: tabular-nums`, Tailwind `tabular-nums`),
  so columns of digits line up and don't jitter when values change.

### WCAG AA check (computed 2026-12-16, light values updated 2026-12-18)

Normal text needs 4.5:1. Large text and UI components (focus rings, icons, chart marks) need 3:1.

| Color | Dark on bg / surface | Light on bg / surface |
|---|---|---|
| text | 15.93 / 14.48 | 17.00 / 18.08 |
| muted | 6.34 / 5.77 | 5.52 / 5.88 |
| accent | 10.46 / 9.51 | 4.67 / 4.97 |
| gain | 8.26 / 7.51 | 4.66 / 4.95 |
| loss | 5.92 / 5.38 | 4.64 / 4.94 |
| border | 1.42 / 1.29 | 1.17 / 1.24 |

- **Both themes pass AA for normal text** with the values above.
- **Decided 2026-12-18 (option A):** the original light values (accent `#B07A12` 3.50:1, gain `#0E9B6A`
  3.34:1, loss `#D23A48` 4.45:1 on the background) failed AA for normal text. They were replaced everywhere
  by the nearest passing shades, rather than keeping two variants per color. Dark is unchanged.
- Border is decorative, so it's exempt. Focus indicators must not rely on it: use the accent, which
  passes 3:1 in both themes.

## Themes

- First visit follows the system setting (`prefers-color-scheme`).
- A sun/moon toggle in the header switches themes and remembers the choice (localStorage). A remembered
  choice wins over the system setting.
- No flash of the wrong theme on load. The theme class must be set before first paint, by a tiny inline
  script in `<head>` (or `next-themes`, which does the same). `<html>` needs `suppressHydrationWarning`,
  because the class differs from the server render.
- Chart colors follow the theme, including when it's toggled on an open page.
- WCAG AA in both themes (see above).

Where the code changes:
- `apps/web/src/app/layout.tsx` currently forces `className="dark"` and `colorScheme: "dark"`.
- `apps/web/src/app/globals.css` holds the shadcn tokens in `:root` (light) and `.dark`. Map the palette
  onto them: `--background`, `--card`/`--popover` (surface), `--border`/`--input`, `--foreground`,
  `--muted-foreground`, `--ring` (accent). Add `--gain` and `--loss`.
- `apps/web/src/components/price-chart.tsx` hard-codes `UP`, `DOWN`, grid and text colors. Read them
  from the CSS variables, and re-apply with `chart.applyOptions` / `series.applyOptions` when the theme
  changes.
- Add a theme-toggle test (remembered choice wins; system setting used when there's none).

## Search

- The input **displays** uppercase as you type. Matching stays case-insensitive.
- Suggestions appear from the first character.
- Ranking: tickers starting with the input first, then company-name matches.
- Each row shows the ticker, company name, and daily % change (gain/loss color + ▲/▼, tabular numbers).
- Keyboard ↑/↓/Enter/Esc, and mouse click.

Already done in M2 (keep working):
- Case-insensitive matching, suggestions from 1 character, ranking exact ticker → ticker prefix → name
  (`apps/api/atlas_api/routes/search.py`).
- ↑/↓ (wrapping), Enter, Esc, click, and ARIA combobox semantics (`apps/web/src/components/search-box.tsx`,
  with tests).

Gaps:
- **Uppercase display.** Use CSS `uppercase` on the input so the value stays as typed. Keep the
  placeholder in normal case (`placeholder:normal-case`).
- **Daily % change.** Search results don't include prices yet. The API needs to return `last_close` and
  `change_pct` for each result, from the two latest bars of that ticker. These must be **split-adjusted**:
  a split between those two days would otherwise show as a fake crash or spike. Show "—" when there's no
  previous bar. Needs API tests, including a split between the two days.
- Today the row shows the sector. The spec replaces it with % change.
