# Deploying Atlas to Vercel (Hobby, free)

Atlas is deployed as **two Vercel projects from the same GitHub repo**:

| Project     | Root Directory | What it is                          |
|-------------|----------------|-------------------------------------|
| `atlas-api` | `apps/api`     | FastAPI as a Vercel Python function |
| `atlas-web` | `apps/web`     | Next.js frontend                    |

Deploy the API first, because the web project needs its URL.

Before you start, push your latest commits to GitHub (`git push`) and make sure you're signed in to
vercel.com with your GitHub account. Hobby needs no credit card.

---

## 1. Deploy the API (`atlas-api`)

1. Go to **vercel.com → Add New… → Project**.
2. Under **Import Git Repository**, find `atlas` and click **Import**.
   (If it isn't listed: **Adjust GitHub App Permissions →** give Vercel access to the `atlas` repo, then come back.)
3. On **Configure Project**:
   - **Project Name**: `atlas-api`
   - **Root Directory**: click **Edit**, choose `apps/api`, click **Continue**.
   - **Framework Preset**: should switch to **FastAPI** by itself. If it shows **Other**, leave it as is: Vercel still
     detects `index.py` and `pyproject.toml`.
   - **Build and Output Settings**: leave everything at the defaults.
   - **Environment Variables**: add `ATLAS_ENV` = `production`.
4. Click **Deploy** and wait for "Congratulations!" (about a minute).
5. Click **Continue to Dashboard**. Under **Domains**, copy the production URL, e.g. `https://atlas-api-xxxx.vercel.app`.
6. Check it: open `https://atlas-api-xxxx.vercel.app/api/v1/health` in a browser. You should see
   `{"status":"ok","version":"0.1.0","env":"production"}`. Interactive docs are at `/api/v1/docs`.

## 2. Deploy the web app (`atlas-web`)

1. **vercel.com → Add New… → Project**, then **Import** the same `atlas` repo again.
2. On **Configure Project**:
   - **Project Name**: `atlas-web`
   - **Root Directory**: **Edit**, choose `apps/web`, **Continue**.
   - **Framework Preset**: **Next.js** (detected automatically).
   - **Build and Output Settings**: defaults.
   - **Environment Variables**: add `API_BASE_URL` = the API URL from step 1.5, e.g. `https://atlas-api-xxxx.vercel.app`
     (no trailing slash, no `/api/v1`).
3. Click **Deploy**.
4. Open the production URL (`https://atlas-web-xxxx.vercel.app`). The dark home page should read **API: ok**.

## 3. After the first deploy

- Every push to `main` redeploys both projects. Pushes to other branches create preview deployments.
- To skip rebuilding a project when only the other app changed (optional): **Project → Settings → Build and Deployment →
  Ignored Build Step**, choose **Custom**, and enter `git diff --quiet HEAD^ HEAD -- .` (this checks the project's
  Root Directory).
- Changing an environment variable takes effect only after a redeploy: **Deployments → ⋯ → Redeploy**.
- From M2 on, add `DATABASE_URL` (the **atlas-prod** Supabase session-pooler string) to the **atlas-api** project's
  environment variables.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Web shows **API: unreachable** | Check that `API_BASE_URL` on `atlas-web` is exactly the API's production URL, then redeploy `atlas-web`. Hover the red badge to see the error. |
| API URL asks you to log in | That's **Deployment Protection** on a *preview* URL. Use the production domain, or turn it off for previews in **Settings → Deployment Protection**. |
| API build: "No entrypoint found" | Root Directory must be `apps/api` (the folder that contains `index.py`). |
| API returns 404 at `/` | Expected: every route is under `/api/v1/`. |
| Web build fails on types | Run `npm run typecheck` locally. CI runs the same check on every push. |
