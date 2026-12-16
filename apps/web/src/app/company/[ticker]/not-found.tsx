import Link from "next/link";

export default function CompanyNotFound() {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-3 px-6 py-16">
      <h1 className="text-2xl font-semibold">Company not found</h1>
      <p className="text-muted-foreground">
        Atlas covers current S&amp;P 500 companies. Try the search box, or{" "}
        <Link href="/company/NVDA" className="underline underline-offset-2">
          NVDA
        </Link>
        .
      </p>
    </main>
  );
}
