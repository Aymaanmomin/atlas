"use client";

import { usePathname } from "next/navigation";

import { SearchBox } from "@/components/search-box";

/** The home page has its own large search box, so the header one hides there. */
export function HeaderSearch() {
  const pathname = usePathname();
  if (pathname === "/") return <div className="ml-auto" />;
  return <SearchBox className="ml-auto" />;
}
