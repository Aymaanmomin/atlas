"use client";

import { useRouter } from "next/navigation";
import { useEffect, useId, useRef, useState } from "react";

import { Input } from "@/components/ui/input";
import type { SearchResult } from "@/lib/api";
import { formatChange } from "@/lib/format";
import { cn } from "@/lib/utils";

const DEBOUNCE_MS = 150;

/** Accessible combobox: type to search, ↑/↓ to move, Enter to open, Esc to close. */
export function SearchBox({ className, autoFocus }: { className?: string; autoFocus?: boolean }) {
  const router = useRouter();
  const listId = useId();
  const [query, setQuery] = useState("");
  const [fetched, setFetched] = useState<SearchResult[]>([]);
  const [active, setActive] = useState(0);
  const [open, setOpen] = useState(false);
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
        if (!res.ok) return;
        setFetched((await res.json()) as SearchResult[]);
        setActive(0);
        setOpen(true);
      } catch {
        // aborted by a newer keystroke, or offline: keep the previous results
      }
    }, DEBOUNCE_MS);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [query]);

  // Derived, not stored: an empty query shows nothing without an extra state update.
  const results = query.trim() ? fetched : [];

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
    <div className={cn("relative w-full max-w-md", className)}>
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
        className="uppercase placeholder:normal-case"
        autoComplete="off"
        spellCheck={false}
        autoFocus={autoFocus}
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        onKeyDown={onKeyDown}
        onFocus={() => setOpen(true)}
        onBlur={() => setTimeout(() => setOpen(false), 100)}
      />
      {expanded && (
        <ul
          id={listId}
          role="listbox"
          aria-label="Search results"
          className="absolute z-50 mt-1 max-h-80 w-full overflow-auto rounded-lg bg-popover p-1 text-sm text-popover-foreground shadow-lg ring-1 ring-foreground/10"
        >
          {results.map((r, i) => (
            <li
              key={r.ticker}
              id={optionId(i)}
              role="option"
              aria-selected={i === active}
              className={cn(
                "relative flex cursor-pointer items-baseline gap-3 rounded-md py-1.5 pr-2 pl-3",
                i === active &&
                  "bg-accent text-accent-foreground before:absolute before:inset-y-1.5 before:left-0.5 before:w-0.5 before:rounded-full before:bg-brand",
              )}
              onMouseEnter={() => setActive(i)}
              onMouseDown={(e) => {
                e.preventDefault();
                go(r);
              }}
            >
              <span className="w-14 shrink-0 font-mono font-medium">{r.ticker}</span>
              <span className="min-w-0 flex-1 truncate">{r.name}</span>
              <ChangeCell pct={r.change_pct} />
            </li>
          ))}
        </ul>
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
