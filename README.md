# PrepForge AI

A placement and interview **practice** platform for engineering students. It has company-style question banks,
server-timed aptitude tests, coding practice, AI mock interviews that ask follow-up questions, and progress analytics.

> PrepForge AI is for practice and learning. AI feedback is practice feedback and does **not** predict hiring
> outcomes. Questions are practice questions of the same type as publicly documented company tests. They are never
> presented as real past papers.

## Contents

- [Features](#features)
- [How questions are picked](#how-questions-are-picked)
- [Tech stack and layout](#tech-stack-and-layout)
- [Local setup](#local-setup-windows-powershell)
- [Running](#running)
- [Tests](#tests)
- [Configuration](#configuration-backendenv)
- [Deployment](#deployment)
- [Admin and pool commands](#admin-and-pool-commands)
- [API routes](#api-routes)
- [Frontend pages](#frontend-pages)

## Features

| Area | What it does |
|---|---|
| **Question bank** | Search and filter by category, difficulty, company, type and topic. Each visit shows a new shuffled set of up to 50 questions, with unseen questions first. Hints, answer check, explanations and "Report a wrong answer". |
| **Companies** | Company test patterns with public sources. One-question-at-a-time topic practice, company practice tests and mock interviews. |
| **Assessments** | Server-timed tests with sections, optional negative marking, and per-question timing. Template tests, company tests, or your own custom drill. |
| **Coding** | Python, C, C++ and Java problems with hidden test cases, run on Wandbox (free) or Judge0. |
| **Interviews** | Resume-based and company mock interviews with follow-up questions, voice answers (speech-to-text) and a rubric report. |
| **Analytics** | Timed-test scores, practice accuracy (bank and topic practice), weak topics, coding and interview progress. |
| **Admin** | Question review, AI question generation, wrong-answer reports, question pool and batches, users. |

**Categories:** numerical ability, quantitative aptitude, logical reasoning, verbal ability, data interpretation,
programming logic, CS fundamentals, **UI/UX design**, technical, HR, behavioural and managerial.

## How questions are picked

Every question belongs to a company and is either **AI-generated** (by an AI model or a code template) or
**authentic** (an original paraphrase of a publicly documented interview theme, with a source link).

| Where | How questions are chosen | AI : authentic | Marked as seen | Counts as "used" | Result saved |
|---|---|---|---|---|---|
| Question bank | Filters → unseen first → shuffled per visit → max 50, 10 per page | ~50 : 50 | On answer check | On answer check | Analytics → Practice |
| Company topic practice | Maths topics: a fresh variant with new numbers each time. Other topics: a question you haven't seen yet | Topic pool | When shown | On answer check | Analytics → Practice |
| Assessments | Category or topic pool. Not seen by you and not used by anyone come first | ~70 : 30 | When the test starts | Yes | Analytics → Timed tests |

**Batches.** The live pool is one active batch of about 675 questions (70% AI, 30% authentic). When 90% of the
batch's objective questions have been used, a new batch is built in the background. It is filled from unused
questions, then the reserve, then new AI questions. Near-duplicates of earlier batches are skipped. Used questions
of the old batch are retired.

Maths-topic variants are built from a code template each time and never stored, so they never run out and don't
count towards a batch.

## Tech stack and layout

```
frontend/     Next.js 16 web app (TypeScript, Tailwind CSS 4, Recharts, Monaco), built as a static site
backend/      FastAPI API (Python 3.14, PostgreSQL via psycopg, Alembic migrations, Qdrant client)
ai-service/   AI package `prepforge_ai`: LLM, embeddings, rerank, speech-to-text, answer search,
              AI interviewer, originality check (installed into the backend)
render.yaml          Render Blueprint (database + API + static site)
docker-compose.yml   Optional PostgreSQL / Qdrant / whole app in containers
```

The browser only talks to the website's own address. Calls to `/api/*` are forwarded to the FastAPI backend, so
the httpOnly login cookie works without CORS. In development Next.js forwards them; in production Render's rewrite
rule does; in Docker, nginx does.

## Local setup (Windows, PowerShell)

**You need:** Python 3.14, Node.js 24 and PostgreSQL. Docker Desktop is optional (Qdrant server, self-hosted
Judge0). The app uses its own databases, `prepforge_ai_dev` and `prepforge_ai_test`.

Run these from the repository root.

1. Create the two databases (once):

```powershell
psql -h localhost -U postgres -c "CREATE DATABASE prepforge_ai_dev" -c "CREATE DATABASE prepforge_ai_test"
```

2. Create the backend virtual environment and install dependencies:

```powershell
python -m venv .venv
```

Run the install from inside `backend`, because `requirements.txt` installs `../ai-service` relative to the current
folder:

```powershell
cd backend; ..\.venv\Scripts\python.exe -m pip install -r requirements.txt; cd ..
```

3. Copy the example config, then open `backend\.env` in an editor and fill in `DATABASE_PASSWORD` and
   `JWT_SECRET`. This command prints a good secret:

```powershell
Copy-Item backend\.env.example backend\.env
```

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

4. Create the tables, load the seed data and build the search index:

```powershell
cd backend; ..\.venv\Scripts\alembic.exe upgrade head; ..\.venv\Scripts\python.exe -m app.seed.seed; ..\.venv\Scripts\python.exe -m app.cli reindex; cd ..
```

The seed is safe to run again. It only adds what is missing, for example new questions after an update.

5. Optional: create an administrator. You type the password when asked.

```powershell
cd backend; ..\.venv\Scripts\python.exe -m app.cli create-admin --email you@example.com --name "Your Name"; cd ..
```

6. Install the frontend dependencies:

```powershell
npm --prefix frontend install
```

## Running

Backend API on http://127.0.0.1:8000 (interactive docs at `/docs`):

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload --port 8000
```

Frontend on http://localhost:3000, in a second terminal:

```powershell
npm --prefix frontend run dev
```

If the backend runs on another port, create `frontend\.env.local` with `API_URL=http://127.0.0.1:<port>`.

**Qdrant (vector search):** by default the backend uses embedded local mode (files in `backend/storage/qdrant`,
one process only). In this mode, stop the API before running `reindex`, or use **Admin → Rebuild index** while it
runs. For a Qdrant server, start it with the command below, set `QDRANT_URL=http://localhost:6333` in
`backend\.env`, and reindex:

```powershell
docker compose up -d qdrant
```

## Tests

Backend tests run only against `TEST_DATABASE_NAME` (the name must end in `_test`), and every test is rolled back:

```powershell
cd backend; ..\.venv\Scripts\python.exe -m pytest -q; cd ..
```

Frontend lint, type check and production build:

```powershell
npm --prefix frontend run lint; npm --prefix frontend run typecheck; npm --prefix frontend run build
```

GitHub Actions runs both on every push to `main` and on pull requests (`.github/workflows/ci.yml`).

## Configuration (`backend/.env`)

| Variable | Purpose | Where to get it |
|---|---|---|
| `DATABASE_HOST/PORT/USER/PASSWORD` | PostgreSQL connection | Your PostgreSQL install |
| `DATABASE_NAME` / `TEST_DATABASE_NAME` | Dev and test databases | Default `prepforge_ai_dev` / `prepforge_ai_test` |
| `JWT_SECRET` | Signs login tokens. Required in production | Generate with the command above |
| `AUTH_COOKIE_SECURE` | `true` in production (HTTPS) | - |
| `CORS_ORIGINS` | Allowed browser origins (JSON list) | Default `["http://localhost:3000"]` |
| `LLM_PROVIDER` / `EMBEDDING_PROVIDER` / `RERANK_PROVIDER` | `mock` (default) or `nvidia` | - |
| `NVIDIA_API_KEY` | NVIDIA API catalog key (uses credits) | build.nvidia.com → sign in → "Get API Key" |
| `NVIDIA_CHAT_MODEL` | Default `nvidia/nemotron-3-ultra-550b-a55b` | `https://integrate.api.nvidia.com/v1/models` |
| `NVIDIA_EMBEDDING_MODEL` / `NVIDIA_EMBEDDING_DIMENSIONS` | Default `nvidia/nemotron-3.5-embed-1b`, 1024 | docs.api.nvidia.com |
| `QDRANT_URL` / `QDRANT_API_KEY` | Qdrant server (empty = embedded) | Local Docker or Qdrant Cloud |
| `STT_PROVIDER` / `STT_BASE_URL` / `STT_API_KEY` / `STT_MODEL` / `STT_LANGUAGE` | Speech-to-text for interview answers (`none` or `openai_compatible`) | **Groq** (free): console.groq.com → API Keys, with `https://api.groq.com/openai` and `whisper-large-v3-turbo` |
| `CODE_RUNNER` | `wandbox` (free, no key) or `judge0` | - |
| `JUDGE0_RAPIDAPI_KEY` / `JUDGE0_RAPIDAPI_HOST` | Hosted Judge0 (paid per use) | rapidapi.com → Judge0 CE |
| `JUDGE0_URL` / `JUDGE0_AUTH_TOKEN` | Self-hosted Judge0 | See below |
| `QUESTION_BATCH_SIZE` / `QUESTION_BATCH_THRESHOLD` / `QUESTION_POOL_AI_RATIO` | Batch size (675), new-batch threshold (0.9), AI share (0.7) | - |

Restart the API after changing `.env`. The Settings page shows which integrations are active, in mock mode or
unavailable.

**NVIDIA NIM:** set `LLM_PROVIDER=nvidia` and `NVIDIA_API_KEY`. Optionally also set `EMBEDDING_PROVIDER=nvidia` and
`RERANK_PROVIDER=nvidia`, then reindex. If NVIDIA returns 402 or 429, that interview turn falls back to the mock
provider and is labelled `mock-fallback`.

**Code execution:** candidate code never runs on the API server. Wandbox (the default) is a free public runner with
no uptime guarantee; a submit usually takes 5–15 seconds. For heavier use, self-host Judge0: download
`judge0-v1.13.1.zip` from github.com/judge0/judge0/releases, set the passwords in `judge0.conf`, run
`docker compose up -d db redis` and then `docker compose up -d` in that folder, and set
`JUDGE0_URL=http://localhost:2358` and `CODE_RUNNER=judge0`.

Coding problems live in `backend/app/seed/coding_problems.json`. Their expected outputs are computed from reference
solutions by `backend/scripts/build_coding_problems.py`. Edit that script, run it, then run the seed.

## Deployment

### Render (recommended)

`render.yaml` is a Render Blueprint. In Render: **New → Blueprint →** pick this repository. It creates:

| Service | Type | Notes |
|---|---|---|
| `prepforge-db` | PostgreSQL | Free plan |
| `prepforge-api` | Python web service | Runs `alembic upgrade head` on every start. Fill in the `sync: false` secrets in the dashboard |
| `prepforge-web` | **Static Site** | `npm run build` exports plain HTML/CSS/JS to `frontend/out`. A rewrite rule forwards `/api/*` to the API |

After the first deploy:

1. If your API's address is not `https://prepforge-api.onrender.com`, update the `/api/*` rewrite in `render.yaml`
   (or in **prepforge-web → Redirects/Rewrites**).
2. Set `CORS_ORIGINS` on the API to your site's address, for example `["https://prepforge-web.onrender.com"]`.
3. Run the seed once. On the free plan there is no Shell tab, so run it from your computer against the Render
   database: copy the **External** connection details from `prepforge-db`, set them as `DATABASE_HOST`,
   `DATABASE_PORT`, `DATABASE_USER`, `DATABASE_PASSWORD` and `DATABASE_NAME` in the PowerShell window, then run
   `python -m app.seed.seed` from `backend`. Environment variables override `backend/.env`.
4. Check `https://<your-api>.onrender.com/health/ready`, then log in on the site and refresh the page to confirm
   you stay logged in.

Render cannot turn an existing Web Service into a Static Site. If `prepforge-web` was created as a Node web service
before, delete it and sync the Blueprint again.

### Docker

```powershell
docker compose --profile app up -d --build
```

This runs Qdrant, the API (on port 8000, using `backend/.env`) and the website on http://localhost:3000. The API
connects to the PostgreSQL on your computer (`host.docker.internal`). To run PostgreSQL in Docker as well, add
`--profile postgres`. The website container is nginx serving the static build and forwarding `/api/*` to the API
(`frontend/nginx.conf`).

## Admin and pool commands

All commands run from `backend` with the virtual environment's Python, for example:

```powershell
cd backend; ..\.venv\Scripts\python.exe -m app.cli pool-report; cd ..
```

| Command | What it does |
|---|---|
| `create-admin --email … --name …` | Create an administrator |
| `reindex` | Rebuild the vector search index |
| `generate --all --per-topic 3` | Generate company-style questions (`--company tcs`, `--only template` or `--only ai` to narrow it) |
| `pool-report` | Pool size, AI/authentic mix and batch utilization |
| `pool-rebalance` | Rebalance the active batch to the 70/30 mix |
| `batch-status` | Active batch and whether a new one is due |
| `next-batch [--force] [--no-ai]` | Build and activate the next batch |
| `import-authentic file.json` | Import source-attributed questions |
| `sync-patterns` | Load new company pattern sources and their documented topics |

**How generated questions are checked:** maths topics come from code templates, which calculate the answer exactly.
Other topics come from the NVIDIA model. They are saved only if the structure is valid, any numeric answer matches,
and two independent solves with shuffled options agree with the answer key. Admins approve or reject questions on
`/admin`.

## API routes

| Area | Routes |
|---|---|
| Health | `GET /health`, `GET /health/ready` |
| Auth | `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `GET/PATCH/DELETE /auth/me`, `POST /auth/me/password` |
| Companies | `GET /companies`, `GET /companies/{slug}`, `POST /companies` (admin), `PUT /companies/{slug}/topic-map` (admin) |
| Questions | `GET /questions` (search, filters, `shuffle`, pagination), `GET /questions/topics`, `GET /questions/{id}`, `GET /questions/{id}/hint`, `GET /questions/{id}/answer`, `POST /questions/{id}/check`, `POST/PUT/DELETE /questions` (admin), `PATCH /questions/{id}/review` (admin) |
| Practice | `GET /practice/next?company=&topic=`, `POST /practice/check` |
| Reports | `POST /questions/{id}/report`, `GET /notifications`, `POST /notifications/{id}/read`, `POST /notifications/read-all` |
| Assessments | `GET/POST /assessments/templates`, `POST/GET /assessments/attempts`, `GET /assessments/attempts/{id}`, `POST .../items/{item}/view`, `PUT .../items/{item}`, `POST .../next-section`, `POST .../submit`, `GET .../result` |
| Coding | `GET /coding/status`, `GET /coding/problems`, `GET /coding/problems/{slug}`, `POST .../run`, `POST .../submit`, `GET .../submissions`, `POST .../feedback` |
| Interviews | `GET /interviews/rubric`, `POST/GET /interviews`, `GET/DELETE /interviews/{id}`, `POST /interviews/{id}/answer`, `POST /interviews/{id}/end`, `GET /interviews/{id}/report`, `PUT /interviews/{id}/camera-observations`, `POST /interviews/transcribe` |
| Resumes | `POST/GET /resumes`, `GET/DELETE /resumes/{id}` |
| Analytics | `GET /analytics/overview` |
| Retrieval | `GET /retrieval/search`, `GET /retrieval/status` (admin), `POST /retrieval/reindex` (admin) |
| Admin | `GET /admin/overview`, `GET/PATCH /admin/users`, `GET /admin/reports`, `POST /admin/reports/...resolve`, `GET /admin/question-pool/report`, `GET /admin/question-pool/batches`, `POST /admin/question-pool/rebalance`, `POST /admin/question-pool/next-batch`, `GET/POST /admin/generation/...` |

Errors always look like `{"error": {"code": "...", "message": "...", "details": ...}}`.

## Frontend pages

| Page | Address |
|---|---|
| Landing, log in, sign up | `/`, `/login`, `/register` |
| Dashboard | `/dashboard` |
| Question bank | `/questions` (accepts `?category=`, `?company=`, `?topic=`) |
| Companies | `/companies`, `/companies/detail?slug=tcs` |
| Assessments | `/assessments`, `/assessments/attempt?id=57` (timed runner), `/assessments/result?id=57` |
| Coding | `/coding`, `/coding/problem?slug=two-sum` |
| Interviews | `/interviews`, `/interviews/room?id=12`, `/interviews/report?id=12` |
| Resumes, analytics, settings | `/resumes`, `/analytics`, `/settings` |
| Admin (admins only) | `/admin`, `/admin/login` |

Pages that show one test, problem, company or interview take their ID from the query string (`?id=` or `?slug=`),
so the whole site can be built as static files.
