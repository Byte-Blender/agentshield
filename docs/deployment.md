# Deployment

## Local

```powershell
uv sync --all-packages --all-extras
uv run agentshield-backend                      # API :8000
cd dashboard; npm install; npm run dev           # UI :5173
```

## Docker Compose

```powershell
docker compose up --build
```

- Dashboard: http://localhost:5173 (nginx proxies `/api` to the backend)
- API: http://localhost:8000/docs
- Data persists in the `agentshield-data` volume (SQLite by default)

## Configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `AGENTSHIELD_DATA_DIR` | `data/` | SQLite DB + artifacts |
| `AGENTSHIELD_DATABASE_URL` | `sqlite:///data/agentshield.db` | Any SQLAlchemy URL, e.g. PostgreSQL |
| `AGENTSHIELD_AGENTS_DIR` | `examples/` | Directory agents are loaded from |
| `AGENTSHIELD_ARTIFACTS_DIR` | `data/artifacts` | Sandbox workspaces during runs |
| `AGENTSHIELD_CORS_ORIGINS` | `http://localhost:5173,...` | Allowed dashboard origins |
| `AGENTSHIELD_AUTH_REQUIRED` | `0` | Set to `1` to require API keys |

## Production checklist

- Set `AGENTSHIELD_AUTH_REQUIRED=1` for any shared deployment.
- Point `AGENTSHIELD_DATABASE_URL` at PostgreSQL (`postgresql+psycopg://…`); add `psycopg` to the backend dependencies.
- Run the backend behind TLS; the dashboard should be served from the same origin or an allowed CORS origin.
- Replace the in-process assessment queue with Redis + Celery before running multiple API workers (the engine's agent registry is process-global).
- Only connect agents you own or are authorized to assess.

## Deploy: Vercel (frontend) + Render (backend) + Supabase (database)

All three have free tiers. Total cost: $0. Order matters because each step needs an URL from the previous one.

### 1. Database - Supabase

1. Create a project at [supabase.com](https://supabase.com) (free plan), pick the region closest to your Render region.
2. Open **Project Settings -> Database -> Connection string**. Copy the **Session pooler** URI (host `...pooler.supabase.com`, port `5432`). The direct connection is IPv6-only, which many hosts cannot reach.
3. Convert it to a SQLAlchemy URL for psycopg:

```
postgresql+psycopg://postgres.<project-ref>:<db-password>@aws-0-<region>.pooler.supabase.com:5432/postgres?sslmode=require
```

Tables are created automatically when the API starts (`create_all` in the lifespan). Nothing to run manually.

### 2. Backend - Render

1. Push this repository to GitHub.
2. Render -> **New -> Blueprint**, select the repo - it picks up `render.yaml`. (Or New Web Service -> Docker, Dockerfile `packages/backend/Dockerfile`, context `.`.)
3. Set the environment variables:
   - `AGENTSHIELD_DATABASE_URL` = the Supabase URL from step 1 (mark as secret)
   - `AGENTSHIELD_AUTH_REQUIRED` = `1` (already in the blueprint)
   - `AGENTSHIELD_CORS_ORIGINS` = your Vercel URL (fill in after step 3; Render restarts on change)
4. Deploy, then check `https://<service>.onrender.com/health`.

Free-tier notes: the service sleeps after 15 minutes without traffic (~1 minute to wake), and the disk is ephemeral - which is why the database lives in Supabase.

### 3. Frontend - Vercel

1. Vercel -> **Add New Project**, import the same repository.
2. **Root Directory:** `dashboard`. Framework preset: Vite. Build `npm run build`, output `dist` (auto-detected).
3. Environment variable: `VITE_API_BASE` = `https://<service>.onrender.com` (your Render URL).
4. Deploy. `dashboard/vercel.json` already rewrites all routes to `index.html` so deep links like `/assessments/1` survive a refresh.
5. Copy the Vercel URL into Render's `AGENTSHIELD_CORS_ORIGINS` and wait for the restart.

### 4. Create an account and connect

With auth enabled, create a user and get an API key:

```powershell
Invoke-RestMethod -Method Post -Uri https://<service>.onrender.com/api/v1/auth/register `
  -ContentType "application/json" `
  -Body '{"email": "you@example.com", "password": "a-long-password"}'
```

Paste the returned `api_key` into the dashboard sidebar (**API key**) and connect the demo agent (`demo_agent.py` is inside the image) or your own module.

### Caveats

- Render free instances sleep; the first dashboard request after idle can take ~1 minute.
- Supabase free projects pause after long inactivity and have storage limits.
- Keep `AGENTSHIELD_AUTH_REQUIRED=1` on anything public, and only keep trusted agent modules in the agents directory - assessments execute that Python code.
- After changing the Render env vars, redeploy/restart before testing the dashboard.

## External integrations not included

These need third-party accounts/credentials, so they are documented instead of faked:

- **Payments** - plans and quotas are enforced, but no card payments. Stripe (or Razorpay for India) needs merchant credentials; the plan catalogue lives in `packages/backend/src/agentshield_backend/plans.py`.
- **GitHub App** - the reusable security gate action works with a repository checkout (`.github/actions/agentshield-gate`); posting PR comments or blocking merges via branch protection requires a GitHub App/token configured in the repository settings.
- **Cloud hosting** - any Docker host works; DNS certificates are environment-specific.
