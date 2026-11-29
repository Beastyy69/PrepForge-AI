# Deployment notes

These steps are guidance; the container setup has not been run end-to-end yet (see the feature checklist).

## Checklist before going public

- `ENVIRONMENT=production` (makes `JWT_SECRET` mandatory) and a long random `JWT_SECRET`.
- Serve over HTTPS and set `AUTH_COOKIE_SECURE=true`.
- `CORS_ORIGINS` set to your real frontend origin only.
- A managed PostgreSQL with backups. Run `alembic upgrade head` on every deploy (the API Dockerfile does this at start).
- Qdrant as a server (`QDRANT_URL`), not embedded mode; run `python -m app.cli reindex` after the first deploy.
- The rate limiter is in-memory per process. With several API workers or replicas, move it to Redis.
- Store secrets in the platform's secret manager, never in the image.
- Judge0 on an isolated host or VM: it runs untrusted code and needs privileged containers.
- Review NVIDIA's current terms, pricing and limits for production use before enabling `LLM_PROVIDER=nvidia`.

## Containers

```powershell
docker compose --profile app up -d --build
```

This builds `backend` together with `ai-service` (uvicorn on 8000, migrations at start) and `frontend` (Next.js on 3000,
proxying `/api` to the `api` service) and starts Qdrant. PostgreSQL is expected on the host
(`DATABASE_HOST=host.docker.internal`) or via `--profile postgres`.

## Health checks

- `GET /health`: liveness (process up)
- `GET /health/ready`: database reachability plus which integrations are configured (no secrets)

Logs are JSON lines on stdout, one per request, with a request id (`x-request-id` header).

## Deploying on Render

Render runs three pieces. No Docker is used on Render (the Dockerfiles are only for `docker compose`).

| Piece | Render type | Name |
|---|---|---|
| Database | PostgreSQL | `prepforge-db` |
| Backend (FastAPI + `ai-service`) | Web Service, Python | `prepforge-api` |
| Frontend (Next.js) | Web Service, Node | `prepforge-web` |

The frontend can't be a **Static Site**: it proxies `/api/*` to the backend (`next.config.ts` rewrites), which
needs a running Next.js server, and that proxy is what keeps the login cookie same-origin.

Two outside services are needed:

- **Qdrant Cloud** (free cluster at cloud.qdrant.io) for the search index. Render's disk is wiped on every deploy,
  so the local embedded Qdrant mode would lose the index.
- **GitHub**: Render deploys from your repository, so the code must be pushed first.

Code execution uses **Wandbox** (`CODE_RUNNER=wandbox`), a free public compile-and-run service: no key, nothing to
host. It has no uptime guarantee, so for many users switch to Judge0 (`CODE_RUNNER=judge0` with `JUDGE0_URL` on your
own VM, or `JUDGE0_RAPIDAPI_KEY`, which is paid per use). Speech-to-text uses Groq Whisper (`STT_*`).

### Option A: Blueprint (recommended)

`render.yaml` describes everything below. Render dashboard -> **New -> Blueprint** -> pick the repo -> fill in the
values it asks for (marked `sync: false`) -> **Apply**. Then do "After the first deploy" below.

### Option B: create each service by hand

#### 1. PostgreSQL

**New -> PostgreSQL**

| Field | Value |
|---|---|
| Name | `prepforge-db` |
| Database | `prepforge_ai` |
| User | `prepforge` |
| Region | Singapore (use the same region for all three) |
| PostgreSQL version | 17 |
| Plan | Free (expires after 30 days) or a paid plan |

After it's created, open **Connect** and keep the **Internal** values (hostname, port, database, username, password)
for the API, and the **External** hostname for seeding from your PC.

#### 2. Backend: `prepforge-api`

**New -> Web Service** -> connect the GitHub repo.

| Field | Value |
|---|---|
| Name | `prepforge-api` |
| Language / Runtime | Python 3 |
| Branch | `main` |
| Region | Singapore |
| Root Directory | `backend` |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health Check Path | `/health` (Advanced) |
| Instance type | Free (sleeps when idle) or Starter |

`requirements.txt` also installs `../ai-service`; that works because Render clones the whole repository.
The start command applies database migrations on every deploy.

Environment variables:

| Key | Value | Notes |
|---|---|---|
| `PYTHON_VERSION` | `3.14.7` | Same as local `.venv` |
| `ENVIRONMENT` | `production` | Makes `JWT_SECRET` mandatory |
| `DATABASE_HOST` | Internal hostname, e.g. `dpg-xxxx-a` | From Postgres -> Connect -> Internal |
| `DATABASE_PORT` | `5432` | |
| `DATABASE_USER` | `prepforge` | |
| `DATABASE_PASSWORD` | the Postgres password | |
| `DATABASE_NAME` | `prepforge_ai` | |
| `JWT_SECRET` | long random string | `python -c "import secrets;print(secrets.token_urlsafe(48))"` (Blueprint generates it) |
| `AUTH_COOKIE_SECURE` | `true` | Render serves HTTPS |
| `CORS_ORIGINS` | `["https://prepforge-web.onrender.com"]` | JSON list; your real web URL |
| `QDRANT_URL` | `https://xxxx.cloud.qdrant.io:6333` | Qdrant Cloud cluster URL |
| `QDRANT_API_KEY` | Qdrant Cloud API key | |
| `LLM_PROVIDER` | `mock` or `nvidia` | Local dev uses `nvidia` |
| `EMBEDDING_PROVIDER` | `mock` or `nvidia` | Changing it later needs a reindex |
| `RERANK_PROVIDER` | `mock` or `nvidia` | |
| `NVIDIA_API_KEY` | `nvapi-...` | Only if any provider is `nvidia` |
| `STT_PROVIDER` | `openai_compatible` | Speech-to-text for interviews |
| `STT_BASE_URL` | `https://api.groq.com/openai` | Groq's OpenAI-compatible endpoint |
| `STT_MODEL` | `whisper-large-v3-turbo` | |
| `STT_API_KEY` | `gsk_...` | console.groq.com -> API Keys (free) |
| `CODE_RUNNER` | `wandbox` | Free code execution at wandbox.org, no key |

Optional (defaults are fine): `NVIDIA_CHAT_MODEL`, `NVIDIA_EMBEDDING_MODEL`, `NVIDIA_EMBEDDING_DIMENSIONS`,
`NVIDIA_VERIFIER_MODEL`, `STT_LANGUAGE` (default `en`), `WANDBOX_URL`, `JUDGE0_RAPIDAPI_KEY` / `JUDGE0_RAPIDAPI_HOST`, `JUDGE0_URL` /
`JUDGE0_AUTH_TOKEN`, `ANSWER_SOURCE_PROVIDER` / `BRAVE_SEARCH_API_KEY`, `LOG_LEVEL`, `ACCESS_TOKEN_MINUTES`.

#### 3. Frontend: `prepforge-web`

**New -> Web Service** -> same repo.

| Field | Value |
|---|---|
| Name | `prepforge-web` |
| Language / Runtime | Node |
| Branch | `main` |
| Region | Singapore |
| Root Directory | `frontend` |
| Build Command | `npm ci && npm run build` |
| Start Command | `npm start` |
| Instance type | Free or Starter |

Environment variables:

| Key | Value | Notes |
|---|---|---|
| `NODE_VERSION` | `24.19.0` | Same as local |
| `API_URL` | `https://prepforge-api.onrender.com` | Your API's public URL, no trailing slash. Read at **build** time |

`npm start` (`next start`) listens on Render's `PORT` automatically.

### After the first deploy

1. **Fix URLs if needed.** If Render gave different URLs than `prepforge-api.onrender.com` /
   `prepforge-web.onrender.com`, update `CORS_ORIGINS` on the API and `API_URL` on the web service, then on the
   web service use **Manual Deploy -> Clear build cache & deploy** (a plain redeploy keeps the old `API_URL`).
2. **Seed data and create an admin from your PC** against the Render database's **External** hostname.
   Use a fresh PowerShell window and close it afterwards, so these variables can't point local work at production:

   ```powershell
   $env:DATABASE_HOST="dpg-xxxx-a.singapore-postgres.render.com"; $env:DATABASE_PORT="5432"; $env:DATABASE_USER="prepforge"; $env:DATABASE_PASSWORD="<password>"; $env:DATABASE_NAME="prepforge_ai"
   cd backend; ..\.venv\Scripts\python.exe -m app.seed.seed; ..\.venv\Scripts\python.exe -m app.cli create-admin --email <your-admin-email>; cd ..
   ```

   The seed is idempotent (safe to re-run). The API must have started once first, so the migrations exist.
3. **Build the search index:** sign in on the web URL as the admin -> **Admin -> Rebuild index**.
4. **Check:** `https://prepforge-api.onrender.com/health/ready` should show `"database":"ok"`,
   `"vector_store"` as a server (not `embedded-local`), and your providers.

### Every later deploy

Push to `main`; both services rebuild automatically and the API runs new migrations at start. After adding
questions locally, they are **not** copied to production; generate or import them against the production database.

### Free-plan limits

- Web services sleep after about 15 minutes idle; the first request then takes up to a minute.
- Free PostgreSQL expires after 30 days: upgrade, or back it up with `pg_dump` using the External URL.
- The rate limiter is in memory, which is fine for one instance.
