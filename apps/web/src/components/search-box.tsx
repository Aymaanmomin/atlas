"use client";

import { useRouter } from "next/navigation";
import { useEffect, useId, useRef, useState } from "react";

import { Input } from "@/components/ui/input";
import type { SearchResult } from "@/lib/api";
import { formatChange, formatTradeDate } from "@/lib/format";
import { SELECTED } from "@/lib/ui";
import { cn } from "@/lib/utils";

const DEBOUNCE_MS = 150;

/** Accessible combobox: type to search, ↑/↓ to move, Enter to open, Esc to close. */
export function SearchBox({
  className,
  autoFocus,
  size = "default",
}: {
  className?: string;
  autoFocus?: boolean;
  size?: "default" | "lg";
}) {
  const router = useRouter();
  const listId = useId();
  const [query, setQuery] = useState("");
  const [fetched, setFetched] = useState<SearchResult[]>([]);
  const [active, setActive] = useState(0);
  const [open, setOpen] = useState(false);
  // Which query the last response answered, and whether it failed: drives the empty/error rows.
  const [settled, setSettled] = useState<{ q: string; failed: boolean }>({
    q: "",
    failed: false,
  });
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const q = query.trim();
    if (!q) return;
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const res = await fetch(`/api/search?q=${encodeURIComponent(q)}`, {
          signal: controller.signal,
        });
        if (!res.ok) throw new Error(`search ${res.status}`);
        setFetched((await res.json()) as SearchResult[]);
        setSettled({ q, failed: false });
        setActive(0);
        setOpen(true);
      } catch {
        if (controller.signal.aborted) return; // a newer keystroke took over
        setFetched([]);
        setSettled({ q, failed: true });
        setOpen(true);
      }
    }, DEBOUNCE_MS);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [query]);

  // Derived, not stored: an empty query shows nothing without an extra state update.
  const q = query.trim();
  const results = q ? fetched : [];
  const answered = q !== "" && settled.q === q;
  const message = !answered
    ? null
    : settled.failed
      ? "Search is unavailable right now. Try again in a moment."
      : results.length === 0
        ? `No S&P 500 company matches “${q}”.`
        : null;
  // Daily change is end-of-day: say which close it is.
  const closeDate = results.reduce<string | null>(
    (latest, r) =>
      r.last_date && (!latest || r.last_date > latest) ? r.last_date : latest,
    null,
  );

  function go(result: SearchResult | undefined) {
    if (!result) return;
    setOpen(false);
    setQuery("");
    inputRef.current?.blur();
    router.push(`/company/${encodeURIComponent(result.ticker)}`);
  }

  function onKeyDown(e: React.KeyboardEvent<HTMLInputElement>) {
    if (e.key === "ArrowDown" && results.length) {
      e.preventDefault();
      setOpen(true);
      setActive((i) => (i + 1) % results.length);
    } else if (e.key === "ArrowUp" && results.length) {
      e.preventDefault();
      setOpen(true);
      setActive((i) => (i - 1 + results.length) % results.length);
    } else if (e.key === "Enter") {
      e.preventDefault();
      if (open) go(results[active]);
    } else if (e.key === "Escape") {
      setOpen(false);
    }
  }

  const expanded = open && results.length > 0;
  const optionId = (i: number) => `${listId}-option-${i}`;

  return (
    <div
      className={cn(
        "relative w-full",
        size === "lg" ? "max-w-xl" : "max-w-md",
        className,
      )}
    >
      <Input
        ref={inputRef}
        type="search"
        role="combobox"
        aria-label="Search S&P 500 companies"
        aria-autocomplete="list"
        aria-expanded={expanded}
        aria-controls={listId}
        aria-activedescendant={expanded ? optionId(active) : undefined}
        placeholder="Search ticker or company…"
        className={cn(
          "uppercase placeholder:normal-case",
          size === "lg" && "h-12 rounded-xl px-4 text-base md:text-base",
        )}
        autoComplete="off"
        spellCheck={false}
        autoFocus={autoFocus}
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        onKeyDown={onKeyDown}
        onFocus={() => setOpen(true)}
        onBlur={() => setTimeout(() => setOpen(false), 100)}
      />
      {open && message && (
        <p
          role="status"
          className="absolute z-50 mt-1 w-full rounded-lg bg-popover px-3 py-2.5 text-sm text-muted-foreground shadow-lg ring-1 ring-border"
        >
          {message}
        </p>
      )}
      {expanded && (
        <div className="absolute z-50 mt-1 w-full overflow-hidden rounded-lg bg-popover text-sm text-popover-foreground shadow-lg ring-1 ring-border">
          <ul
            id={listId}
            role="listbox"
            aria-label="Search results"
            className="max-h-80 overflow-auto p-1"
          >
            {results.map((r, i) => (
              <li
                key={r.ticker}
                id={optionId(i)}
                role="option"
                aria-selected={i === active}
                className={cn(
                  "flex cursor-pointer items-baseline gap-3 rounded-md px-2.5 py-1.5",
                  i === active && SELECTED,
                )}
                onMouseEnter={() => setActive(i)}
                onMouseDown={(e) => {
                  e.preventDefault();
                  go(r);
                }}
              >
                <span className="w-14 shrink-0 font-mono font-medium">
                  {r.ticker}
                </span>
                <span className="min-w-0 flex-1 truncate">{r.name}</span>
                <ChangeCell pct={r.change_pct} />
              </li>
            ))}
          </ul>
          {closeDate && (
            <p className="border-t border-border px-3 py-1.5 text-xs text-muted-foreground">
              Daily change to the close of {formatTradeDate(closeDate)} · not
              real-time
            </p>
          )}
        </div>
      )}
    </div>
  );
}

function ChangeCell({ pct }: { pct: number | null | undefined }) {
  const c = formatChange(pct);
  return (
    <span
      className={cn(
        "ml-auto shrink-0 text-xs font-medium tabular-nums",
        c.tone === "gain" && "text-gain",
        c.tone === "loss" && "text-loss",
        (c.tone === "flat" || c.tone === "none") && "text-muted-foreground",
      )}
    >
      <span aria-hidden>
        {c.arrow && `${c.arrow} `}
        {c.value}
      </span>
      <span className="sr-only">{c.spoken}</span>
    </span>
  );
}
