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

## Free deployment path (verified December 2026)

You can deploy for $0:

1. **Dashboard** -> a static host (Vercel Hobby, Netlify, Cloudflare Pages or GitHub Pages):
   - Build command `npm run build`, output directory `dist` (root: `dashboard/`).
   - Environment variable `VITE_API_BASE=https://<your-api>.onrender.com`.
2. **API** -> Render Free via the included `render.yaml` (no card required):
   - Free instances sleep after 15 minutes idle and take about a minute to wake.
   - The disk is ephemeral, so SQLite data resets on sleep/redeploy. For persistence,
     create a free PostgreSQL (e.g. Neon), set `AGENTSHIELD_DATABASE_URL`
     (`postgresql+psycopg://…`) and add the backend's `postgres` extra to the image.
   - Set `AGENTSHIELD_CORS_ORIGINS` to the dashboard origin and keep
     `AGENTSHIELD_AUTH_REQUIRED=1` on anything public.
3. **Always-on alternative** -> Oracle Cloud Always Free VM: run `docker compose up`
   there and keep the SQLite volume. You own TLS and updates.

Notes: Koyeb's free instance now requires a Pro subscription hold, and Hugging Face
Docker Spaces require a paid plan. Only keep trusted agent modules in the agents
directory of a public deployment - assessments execute that Python code.

## External integrations not included

These need third-party accounts/credentials, so they are documented instead of faked:

- **Payments** - plans and quotas are enforced, but no card payments. Stripe (or Razorpay for India) needs merchant credentials; the plan catalogue lives in `packages/backend/src/agentshield_backend/plans.py`.
- **GitHub App** - the reusable security gate action works with a repository checkout (`.github/actions/agentshield-gate`); posting PR comments or blocking merges via branch protection requires a GitHub App/token configured in the repository settings.
- **Cloud hosting** - any Docker host works; DNS certificates are environment-specific.
