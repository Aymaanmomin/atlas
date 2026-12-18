import Link from "next/link";
import { Suspense } from "react";

import { HeaderSearch } from "@/components/header-search";
import { SearchBox } from "@/components/search-box";
import { ThemeToggle } from "@/components/theme-toggle";

export function SiteHeader() {
  return (
    <header className="sticky top-0 z-40 border-b border-border/60 bg-background/80 backdrop-blur">
      <div className="mx-auto flex h-14 w-full max-w-6xl items-center gap-6 px-6">
        <Link href="/" className="text-lg font-semibold tracking-tight">
          Atlas
        </Link>
        {/* usePathname() on dynamic routes needs a Suspense boundary; the fallback is the same box. */}
        <Suspense fallback={<SearchBox className="ml-auto" />}>
          <HeaderSearch />
        </Suspense>
        <ThemeToggle />
      </div>
    </header>
  );
}
