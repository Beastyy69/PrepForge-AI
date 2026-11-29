# PrepForge AI

A placement and interview **practice** platform for engineering students: company-style question
banks, server-timed aptitude tests, coding practice, resume-based mock interviews with follow-up
questions, and progress analytics.

> PrepForge AI is for practice and learning. AI feedback is practice feedback and does **not**
> predict hiring outcomes. Seed questions are original practice content, and company patterns are
> practice patterns unless explicitly marked as verified.

- Architecture and provider design: [docs/architecture.md](docs/architecture.md)
- What is implemented / tested / blocked: [docs/feature-checklist.md](docs/feature-checklist.md)
- Deployment notes: [docs/deployment.md](docs/deployment.md)
- Question sourcing policy, 70/30 pool and batch lifecycle: [docs/question-pool.md](docs/question-pool.md)

## Repository layout

```
frontend/     Next.js 16 web app (TypeScript, Tailwind CSS 4, Recharts, Monaco)
backend/      FastAPI API (Python 3.14, SQLAlchemy, Alembic, PostgreSQL, Qdrant client)
ai-service/   AI/ML package `prepforge_ai`: LLM, embeddings, rerank, speech-to-text,
              answer search, AI interviewer, originality check (installed into the backend)
docs/         Architecture, checklist, deployment, learning journal (HTML guides in docs/guides/)
docker-compose.yml   Optional Qdrant / PostgreSQL / containerised app
```

## Prerequisites (Windows)

- Python 3.14 and Node.js 24
- PostgreSQL (local install). The app uses its **own** databases: `prepforge_ai_dev` and
  `prepforge_ai_test`. The older `prepforge` / `prepforge_test` databases are never touched.
- Optional: Docker Desktop (for a Qdrant server and Judge0 code execution)

## Local setup (PowerShell, from the repository root)

1. Create the two databases (once). Replace the path if `psql` is elsewhere:

```powershell
psql -h localhost -U postgres -c "CREATE DATABASE prepforge_ai_dev" -c "CREATE DATABASE prepforge_ai_test"
```

2. Backend virtual environment and dependencies:

```powershell
python -m venv .venv
```

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

3. Backend configuration: copy the example and fill in `DATABASE_PASSWORD` and `JWT_SECRET`
   (open the file in an editor, never paste secrets into chat):

```powershell
Copy-Item backend\.env.example backend\.env
```

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

4. Create tables (Alembic migrations), load seed data and build the vector index:

```powershell
cd backend; ..\.venv\Scripts\alembic.exe upgrade head; ..\.venv\Scripts\python.exe -m app.seed.seed; ..\.venv\Scripts\python.exe -m app.cli reindex; cd ..
```

5. (Optional) Create an administrator. The password is typed interactively:

```powershell
cd backend; ..\.venv\Scripts\python.exe -m app.cli create-admin --email you@example.com --name "Your Name"; cd ..
```

6. Frontend dependencies:

```powershell
npm --prefix frontend install
```

## Running

Backend API (http://127.0.0.1:8000, interactive docs at `/docs`):

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload --port 8000
```

Frontend (http://localhost:3000), in a second terminal:

```powershell
npm --prefix frontend run dev
```

The browser only talks to `http://localhost:3000`; Next.js proxies `/api/*` to the backend. If the
backend runs on another port, create `frontend\.env.local` with `API_URL=http://127.0.0.1:<port>`.

PostgreSQL: use your local Windows service, or `docker compose --profile postgres up -d`.

Qdrant: by default the backend uses **embedded local mode** (files in `backend/storage/qdrant`,
single process only). For a Qdrant server:

```powershell
docker compose up -d qdrant
```

then set `QDRANT_URL=http://localhost:6333` in `backend\.env` and run the reindex command again.
In embedded mode, stop the API before running `python -m app.cli reindex` (or use the Admin page's
"Rebuild index" button while the API runs).

## Tests

Backend (uses only `TEST_DATABASE_NAME`; refuses to run unless the name ends in `_test`; every test
is rolled back):

```powershell
cd backend; ..\.venv\Scripts\python.exe -m pytest -q; cd ..
```

Frontend lint, type check and production build:

```powershell
npm --prefix frontend run lint; npm --prefix frontend run typecheck; npm --prefix frontend run build
```

## Environment variables (`backend/.env`)

| Variable | Purpose | Where to get it |
|---|---|---|
| `DATABASE_HOST/PORT/USER/PASSWORD` | PostgreSQL connection | Your local PostgreSQL install |
| `DATABASE_NAME` / `TEST_DATABASE_NAME` | Dev and test databases | Default `prepforge_ai_dev` / `prepforge_ai_test` |
| `JWT_SECRET` | Signs login tokens. Required in production | Generate with the command above |
| `CORS_ORIGINS` | Allowed browser origins (JSON list) | Default `["http://localhost:3000"]` |
| `LLM_PROVIDER` | `mock` (default) or `nvidia` | - |
| `EMBEDDING_PROVIDER` / `RERANK_PROVIDER` | `mock` or `nvidia` | - |
| `NVIDIA_API_KEY` | NVIDIA API catalog key (credit-based, not assumed free) | build.nvidia.com -> sign in -> "Get API Key". Paste it only into `.env` |
| `NVIDIA_CHAT_MODEL` | Default `nvidia/nemotron-3-ultra-550b-a55b` | Model list: `https://integrate.api.nvidia.com/v1/models` |
| `NVIDIA_EMBEDDING_MODEL` / `NVIDIA_EMBEDDING_DIMENSIONS` | Default `nvidia/nemotron-3.5-embed-1b`, 1024 | docs.api.nvidia.com |
| `QDRANT_URL` / `QDRANT_API_KEY` | Qdrant server (empty = embedded) | Local Docker, or Qdrant Cloud console |
| `STT_PROVIDER` / `STT_BASE_URL` / `STT_API_KEY` / `STT_MODEL` / `STT_LANGUAGE` | Speech-to-text for interview answers (`none` or `openai_compatible`) | **Groq** (free): console.groq.com -> API Keys; use `https://api.groq.com/openai` and `whisper-large-v3-turbo`. Or OpenAI / a self-hosted Whisper server |
| `CODE_RUNNER` | Code execution: `wandbox` (free, no key) or `judge0` | Nothing to sign up for with `wandbox` |
| `JUDGE0_RAPIDAPI_KEY` / `JUDGE0_RAPIDAPI_HOST` | Code execution, hosted Judge0 (with `CODE_RUNNER=judge0`) | rapidapi.com -> Judge0 CE (paid per use) |
| `JUDGE0_URL` / `JUDGE0_AUTH_TOKEN` | Code execution, self-hosted Judge0 | Self-hosted Judge0 (below) |

After changing `.env`, restart the API. The Settings page shows which integrations are active, mock
or unavailable.

### Enabling NVIDIA NIM

Set `LLM_PROVIDER=nvidia` and `NVIDIA_API_KEY=...` in `backend\.env`. Optionally also
`EMBEDDING_PROVIDER=nvidia` and `RERANK_PROVIDER=nvidia`, then rerun the reindex command. Usage
consumes NVIDIA credits; a 402/429 from NVIDIA makes that interview turn fall back to the mock
provider, and the turn is labelled `mock-fallback`.

### Company-style question generation

Questions are **practice questions of the same type** as topics reported for each company's test. They are never
presented as real past questions: each carries a "Similar type: TCS NQT · Time and work" label.

- **Maths topics** (percentages, time & work, interest, probability, …) come from templates. Numbers are random and
  the answer is calculated exactly by Python.
- **Other topics** are generated by the NVIDIA model and saved **only if** the structure is valid, any numeric answer
  matches, and **two independent reasoning solves** (with shuffled options) agree with the answer key. Everything
  else is rejected and listed in the job log.
- Admins review questions on **/admin** (Approve, or Reject to hide them from students). Company topic maps are
  in the database and editable with `PUT /companies/{slug}/topic-map`.

Bulk generation from the terminal (can run while the API is up; it writes to the dev database):

```powershell
cd backend; ..\.venv\Scripts\python.exe -m app.cli generate --all --per-topic 3; cd ..
```

Use `--company tcs` for one company and `--only template` or `--only ai` to limit the method. Then click
**Admin → Rebuild index** so the new questions appear in search.

### Question pool and batches

The live pool is about 70% AI-generated / 30% authentic (source-attributed paraphrases), every question has a
company, and it is replaced in batches (default 675) once 90% of the active batch has been served. Report and
manage it with:

```powershell
cd backend; ..\.venv\Scripts\python.exe -m app.cli pool-report; cd ..
```

Other commands: `pool-rebalance`, `batch-status`, `next-batch [--force] [--no-ai]`, `import-authentic file.json`.
Full policy and settings: [docs/question-pool.md](docs/question-pool.md).

### Code execution (Judge0)

Candidate code is never run on the API server. Default: **Wandbox** (`CODE_RUNNER=wandbox` in `backend\.env`), a
free public compile-and-run service at wandbox.org. No key, no Docker. Python, C, C++ and Java; CPU time limits are
enforced inside the program, and busy replies are retried. All test cases of a Run/Submit go in ONE request (a small
harness runs the program once per test in a separate process), so a submit usually takes 5-15 seconds. It has no
uptime guarantee, so for heavier use switch to Judge0 (`CODE_RUNNER=judge0`): self-hosted (free, below) or RapidAPI
(`JUDGE0_RAPIDAPI_KEY`, paid per use).

Coding problems live in `backend/app/seed/coding_problems.json`, generated with expected outputs computed from
reference solutions by `backend/scripts/build_coding_problems.py`. To add or change problems, edit that script,
run it, then run the seed command.

Self-hosted alternative (free, unlimited, needs Docker): follow the official Judge0 instructions:
download the `judge0-v1.13.1.zip` release from github.com/judge0/judge0/releases, set the passwords in
its `judge0.conf`, and run `docker compose up -d db redis` then `docker compose up -d` inside that
folder. Then set `JUDGE0_URL=http://localhost:2358` in `backend\.env`. Judge0's docs note that some
Linux/WSL2 kernels need cgroup v1 settings; check them if submissions fail with internal errors.

## Main API routes

| Area | Routes |
|---|---|
| Health | `GET /health`, `GET /health/ready` |
| Auth | `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `GET/PATCH/DELETE /auth/me`, `POST /auth/me/password` |
| Companies | `GET /companies`, `GET /companies/{slug}`, `POST /companies` (admin) |
| Questions | `GET /questions` (search, filters, pagination), `GET /questions/topics`, `GET /questions/{id}`, `GET /questions/{id}/answer`, `POST /questions/{id}/check`, `POST/PUT/DELETE /questions` (admin) |
| Assessments | `GET/POST /assessments/templates`, `POST/GET /assessments/attempts`, `GET /assessments/attempts/{id}`, `POST .../items/{item}/view`, `PUT .../items/{item}`, `POST .../next-section`, `POST .../submit`, `GET .../result` |
| Interviews | `GET /interviews/rubric`, `POST/GET /interviews`, `GET/DELETE /interviews/{id}`, `POST /interviews/{id}/answer`, `POST /interviews/{id}/end`, `GET /interviews/{id}/report`, `PUT /interviews/{id}/camera-observations`, `POST /interviews/transcribe` |
| Resumes | `POST/GET /resumes`, `GET/DELETE /resumes/{id}` |
| Coding | `GET /coding/status`, `GET /coding/problems`, `GET /coding/problems/{slug}`, `POST .../run`, `POST .../submit`, `GET .../submissions`, `POST .../feedback` |
| Retrieval | `GET /retrieval/search`, `GET /retrieval/status` (admin), `POST /retrieval/reindex` (admin) |
| Analytics | `GET /analytics/overview` |
| Generation (admin) | `GET /admin/generation/topics?company=`, `POST /admin/generation/jobs`, `GET /admin/generation/jobs[/{id}]`, `PATCH /questions/{id}/review`, `PUT /companies/{slug}/topic-map` |

Errors always look like `{"error": {"code": "...", "message": "...", "details": ...}}`.

## Frontend pages

`/` landing · `/login` · `/register` · `/dashboard` · `/questions` · `/companies` and
`/companies/{slug}` · `/assessments`, `/assessments/{id}` (timed runner),
`/assessments/{id}/result` · `/coding`, `/coding/{slug}` · `/interviews`, `/interviews/{id}`,
`/interviews/{id}/report` · `/resumes` · `/analytics` · `/settings` · `/admin` (admins only)
