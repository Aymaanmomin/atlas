# Setup — do this once (about 45 minutes)

## 1. Install the tools
Check each one in a terminal after installing (VS Code: Terminal → New Terminal).

| Tool | Get it | Check |
|---|---|---|
| VS Code | code.visualstudio.com | — |
| Git | git-scm.com (Mac: comes with Xcode tools) | `git --version` |
| Node.js 20 or newer (LTS) | nodejs.org | `node --version` |
| Python 3.12 | python.org | `python3 --version` (Windows: `python --version`) |
| uv | docs.astral.sh/uv (one-line installer) | `uv --version` |
| GitHub CLI (optional, handy) | cli.github.com | `gh --version` |

No Docker needed.

## 2. Create free accounts (no credit card)
- **GitHub** (github.com)
- **Supabase** (supabase.com): create a project named `atlas-dev`. Save the database password.
  Then Connect → copy the connection string (use the "Session pooler" one) — that's your `DATABASE_URL`.
- **Vercel** (vercel.com): sign up with your GitHub account. Nothing to create yet.
- **Massive** (massive.com): free Stocks Basic plan → copy your API key.
- Google AI Studio and Congress.gov keys can wait (M9 and M12).

## 3. Set up the project folder
1. Unzip this kit to a simple path, e.g. `Documents/atlas`. Keep the hidden `.claude` folder
   (Mac Finder: Cmd+Shift+. shows hidden files).
2. VS Code → File → Open Folder → pick `atlas`.
3. Terminal in VS Code:
   ```bash
   git init
   git add -A
   git commit -m "Atlas starter kit"
   ```
4. VS Code's Source Control panel → **Publish to GitHub** → choose **public** repository
   (public = free GitHub Actions minutes, and recruiters can see it).
5. Create a file named `.env` in the project root (Claude is blocked from reading it):
   ```
   DATABASE_URL=postgresql://...your atlas-dev string...
   MASSIVE_API_KEY=...your key...
   SEC_USER_AGENT=Atlas Portfolio Project your@email.com
   ```
   The kit's `.gitignore` already keeps `.env` out of git. Run `git status` to confirm it isn't listed.

## 4. Set up Claude Code in VS Code
1. Extensions panel → search **Claude Code** (publisher: Anthropic) → Install → sign in with your Claude account.
2. In the Claude panel, click the mode indicator under the prompt box → choose **Auto**.
3. Type `/model` and confirm **Opus** is selected (the kit's settings ask for it).
4. Type `/plugins`:
   - Plugins tab → search **playwright** → Install → "Install for this project".
   - Marketplaces tab → add `pbakaus/impeccable` → back to Plugins → install **impeccable** for this project.
   Keep it to these two; every plugin uses some of your usage allowance in every message.

## 5. Start building
Open `docs/BUILD_PLAN.md` and run **M0** exactly as described at the top of that file.
