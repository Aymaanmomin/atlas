# Decisions

One line per decision: date, what, why.

- 2026-12-15: Removed the duplicate `atlas-kit/` folder from git; root files are canonical.
- 2026-12-15: Deploy as two Vercel projects (Root Directory `apps/api` and `apps/web`) from one repo, so each app builds and scales independently on Hobby.
- 2026-12-15: API uses Vercel zero-config FastAPI detection through `apps/api/index.py`, so no vercel.json is needed. Python 3.12 (Vercel's default).
- 2026-12-15: The web app calls the API from the server (Suspense plus `connection()` under Next 16 cacheComponents). The API URL stays server-side and M0 needs no CORS.
- 2026-12-15: `apps/api` is a standalone uv project with its own lock (simple Vercel install). The root `atlas-collectors` project depends on it as an editable path dependency, so models are shared.
- 2026-12-15: apps/api build backend is `uv_build`. The hatchling editable install produced no .pth, so the package wasn't importable from collectors.
- 2026-12-15: `openapi.json` is committed and TS types are generated from it with openapi-typescript. Tests and CI fail if either is stale.
- 2026-12-15: Added mypy (strict) to the API checks. Vitest + Testing Library for the web. Dropped @vitejs/plugin-react (peer conflict, and Vitest handles JSX itself).
- 2026-12-15: Accepted shadcn's `cn` npm package (maintained by shadcn, no install scripts) in place of clsx + tailwind-merge.
- 2026-12-15: Dark mode is forced with `class="dark"` on `<html>`. No light theme or toggle until it's needed.
