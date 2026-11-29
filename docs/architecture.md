# Architecture Notes

PrepForge AI is a **modular monolith**: one FastAPI process with clearly separated modules, one
PostgreSQL database as the source of truth, and optional external services behind small interfaces.
There are no microservices; splitting can happen later if a module needs to scale on its own.

```
Browser (Next.js pages)
   |  same-origin /api/*  (httpOnly session cookie)
Next.js (frontend/) -- rewrite proxy -->  FastAPI (backend/) + prepforge_ai (ai-service/)
                                        |-- PostgreSQL (source of truth, Alembic migrations)
                                        |-- Qdrant (vector index; embedded or server)
                                        |-- NVIDIA API catalog (LLM, embeddings, rerank)  [optional]
                                        |-- Speech-to-text server (Whisper-compatible)     [optional]
                                        `-- Judge0 sandbox (code execution)                [optional]
Camera analysis (MediaPipe) runs entirely in the browser.
```

## Backend modules (`backend/app`)

| Folder | Responsibility |
|---|---|
| `core/` | Settings (`.env`), JWT + bcrypt, error format, JSON logging, rate limiter |
| `db/`, `models/` | SQLAlchemy engine/session and ORM models |
| `schemas/` | Pydantic request/response models (validation lives here) |
| `api/routes/` | HTTP layer: one router per area, thin, calls services |
| `services/questions/` | Question bank: generation, templates, answer checks, per-user pools, wrong-answer reports |
| `services/assessments/` | Timed attempt engine and objective scoring |
| `services/interviews/` | Interview report building, resume parsing |
| `services/search/` | Hybrid retrieval: Qdrant vectors + PostgreSQL full-text |
| `providers/` | Adapter to Judge0 (code execution) |
| `seed/` | Idempotent seed data (original questions) |

## AI/ML package (`ai-service/prepforge_ai`)

A separate Python package, installed into the backend's environment (`-e ../ai-service` in
`backend/requirements.txt`). It never imports the backend, database or ORM models, so it can be
tested or moved into its own process later without changes.

| Module | Responsibility |
|---|---|
| `config.py` | `AISettings` (provider, keys, models). The backend's `Settings` extends it and registers its instance with `use_settings()`, so both read one settings object |
| `errors.py` | `ServiceError`; the backend's `AppError` subclasses it and both render as the standard JSON error |
| `providers/` | NVIDIA chat/embeddings/rerank, mock embedder and reranker, speech-to-text, published-answer search, text helpers |
| `interview/` | AI interviewer (questions, rubric scoring, feedback) and speech metrics |
| `originality.py` | Rejects generated questions that copy a source |

### Data model (main tables)

- `users` (role `candidate`/`admin`), `companies`
- `questions`: text, topic, category, difficulty, type (`mcq`/`numeric`/`subjective`/`coding`),
  options and answer key, **provenance** (`source_type`, `source_url`, `year`, `recruitment_round`,
  `verification_status`, `license_note`), generated `search_vector` (full-text search).
  A DB constraint blocks year/round "past paper" claims on original or AI-generated questions.
- `assessment_templates` → `assessment_attempts` → `attempt_sections` + `attempt_items`
  (items keep a **snapshot** of the question, so later edits never change past results)
- `resumes` (extracted text + parsed JSON; the PDF itself is not stored)
- `interview_sessions` → `interview_turns` (question, answer, rubric evaluation, sources) → `interview_reports`
- `camera_observations`: separate table, never joined into any score
- `coding_problems` → `coding_test_cases` (hidden flag), `coding_submissions`
- `pattern_sources`: public evidence for a company's test pattern (URL, title, date accessed, our own
  summary, `official` / `multiple_reports` / `single_report`, observed counts/timing). Never question text.
  `question_pattern_sources` links each generated question to the evidence it follows.
- `questions.answer_check` (`code_computed` / `code_executed` / `published_source` / `ai_checked` /
  `admin_verified`) and `questions.is_hidden` (3+ reports)
- `user_seen_questions` (per-user "already seen", for no-repeat pools), `question_reports`, `notifications`

Migrations: `0001` describes the pre-Alembic `questions` table (`CREATE TABLE IF NOT EXISTS`), `0002`
adds everything else additively and moves legacy free-text `company` values into `companies`. This
was verified on a restored copy of the old development database (all rows kept).

## Deterministic vs AI

| Deterministic Python (no AI) | AI provider (mock or NVIDIA) |
|---|---|
| Objective scoring, negative marking, timers, auto-submit | Next interview question / follow-up wording |
| Question selection, per-user variants and unseen-first pools (seeded, reproducible) | Answer feedback text and rubric scores |
| Analytics, weak topics, report aggregation | Coding hints (optional) |
| Template answer keys, code-output keys (Judge0), originality check | Non-maths question drafting, source judging, independent solves |
| Speech metrics (WPM, filler words), camera ratios | |
| Interview control flow (when to follow up, when to stop) | |

### Server-enforced timers

An attempt stores `started_at`, `deadline_at` and per-section start times. Every request calls
`refresh(attempt, now)`, which applies any expiry that happened since the last request: it closes
the section at its exact deadline, starts the next one, or auto-submits at the deadline. So timing
is correct even if the browser was closed. Time-on-question is measured on the server from "view"
events. The browser countdown is only a display and re-syncs with the server when it reaches 0.

## Company-pattern question bank

Goal: questions that match each company's **publicly reported** test pattern, with an answer key that is
checked automatically, and different questions for every user and attempt.

**1. Pattern evidence** (`seed/pattern_sources_data.py`, researched 26 Nov 2026: 13 companies, 39 sources).
Only the pattern is recorded (sections, topics, question counts, time, format) in our own words, with the
source link and a confidence level. `Company.topic_map` is rebuilt from this evidence (tracked by
`research_version`), and `pattern_verified` is true **only** when a company's own page confirms the
sections (today: TCS via TCS iON, Amazon via amazon.jobs). Admins can add evidence with
`POST /companies/{slug}/pattern-sources`.

**2. Generation** (`services/questions/question_generation.py`). Every saved question links to up to 3 pattern
sources (topic-specific first) and the UI shows "Pattern based on: <source> · <test> · <topic>".
The originality check (`ai-service/prepforge_ai/originality.py`) rejects text whose content-word Jaccard with any
reference text is > 0.5, or that matches it with only the numbers changed (ordered token overlap
>= 0.85 after masking numbers). Reference text fetched during answer lookup stays in memory only.

**3. Answer verification**, first rule that applies:

| Topic kind | How the key is set | Label |
|---|---|---|
| Maths / computable (`question_templates.py` + `templates_more.py`, 27 topics) | Python computes it exactly | Calculated by code |
| Code output (`C programming output`, `Code output`, `Pointers and memory`) | Code runs in Judge0; the real stdout is the key (AI key overridden if different) | Verified by running code |
| Other topics, published answer found | Reputable sources (`prepforge_ai/providers/answer_search.py`: Wikipedia API, or Brave Search limited to an allowlist) are judged against the options; one agreed answer becomes the key and is cited | Matches published source |
| Other topics, sources disagree | Not published: saved hidden + a `source_conflict` report in the admin queue | - |
| Other topics, nothing found | 2 independent AI solves with shuffled options (+ `NVIDIA_VERIFIER_MODEL` if set); all must agree | Checked by AI |

When the code or source answer differs from the AI's, the code/source wins and the disagreement is stored
in `generation_meta`. Questions go live straight after these checks; no admin approval is needed.
Answer lookup is off by default (`ANSWER_SOURCE_PROVIDER=none`); set `wikipedia` (no key) or `brave`.

**4. Different questions for every user** (`services/questions/question_pool.py`).
- Template topics: a new variant per attempt slot, seeded by `sha256(user_id, attempt_id, position)`
  and stored in the item snapshot (`variant`), so it can be rebuilt exactly for review. Company style
  changes names/difficulty, and TCS-style tests sometimes ask for a typed numeric answer.
- AI topics: unseen-first selection from the company+topic pool (`user_seen_questions`); a pool repeats
  only after the user has seen all of it. Options are shuffled per user (bank: stable per user; attempts:
  per attempt) and the order is stored (`option_order`) so admin fixes can be re-mapped.
- Company assessments use each template section's `topics` and only that company's questions (plus
  others of the same category while a section's AI pool is still empty). Fill pools with
  `python -m app.cli generate --all --only ai --fill-to 50`.

**5. Reports** (`services/questions/reports.py`). Any question can be reported (reason + optional answer). One report
puts it in the admin "Reported questions" queue (sorted by count); 3+ different users hide it automatically.
Admin **fix** saves the new key, marks it admin-verified, re-scores every past attempt that used it and
notifies the reporters; **dismiss** restores it and tells reporters the answer was right; **reject**
removes it. Template-variant reports fix only that attempt item.

**5b. Pool, provenance and batches** (migration 0005, `services/questions/batches.py`). Every question has a
company (`company_id NOT NULL`); `source_type` is `ai_generated` or `authentic` (authentic needs `source_url` +
`source_name`). The active pool is one `question_batches` row (~70% AI / 30% authentic), served unseen-first and
unused-first; at 90% utilization the next batch is built (advisory lock, audit log). See
[question-pool.md](question-pool.md).

**6. Transparency.** Question, assessment, result and company pages show: "Practice questions are original,
written to match publicly reported test patterns. Not actual past questions. Company names are used only to
describe the test pattern; we are not affiliated with these companies." No company logos are used.

## Provider architecture (AI)

Each external capability has an interface and at least one implementation that works offline:

| Capability | Interface | Offline default | Real provider |
|---|---|---|---|
| Interviewer | `Interviewer.next_question / evaluate` | `MockInterviewer` (rule-based, labelled `mock-heuristic`) | `NvidiaInterviewer` (Nemotron via NVIDIA API catalog) |
| Embeddings | `Embedder.embed(texts, input_type)` | `MockHashEmbedder` (lexical feature hashing, **not semantic**) | `NvidiaEmbedder` (`nemotron-3.5-embed-1b`) |
| Reranking | `Reranker.rerank(query, passages)` | `LexicalReranker` (word overlap) | `NvidiaReranker` (`llama-3.2-nv-rerankqa-1b-v2`) |
| Speech-to-text | `stt.transcribe()` | none -> "please type your answer" | Any Whisper-compatible `/v1/audio/transcriptions` server |
| Text-to-speech | browser `speechSynthesis` | built in | - |
| Code execution | `judge0.run()` | unavailable (HTTP 503, UI says so) | Self-hosted Judge0 |

**NVIDIA details checked against docs.api.nvidia.com (Nov 2026):** the hosted chat schema for
Nemotron 3 Ultra documents `reasoning_effort` (we send `none`) but no structured-output field. So the
interviewer asks for JSON in the prompt, validates it with Pydantic, retries once with a repair
message, and otherwise falls back to the mock for that turn (labelled `mock-fallback`). NVIDIA usage
is credit-based (HTTP 402 when credits run out); pricing and production licensing were not
confirmed in the docs read and should be checked on build.nvidia.com before relying on it.

**Prompt-injection handling:** resume text, retrieved questions and candidate answers are wrapped
in `<untrusted_*>` tags (closing tags inside the data are stripped), and the system prompt tells the
model never to follow instructions inside them. Control flow and scoring decisions stay in Python.

## Retrieval pipeline (written explicitly, no framework)

1. Keyword: PostgreSQL `tsvector` + `ts_rank`, with metadata filters in SQL.
2. Semantic: embed the query -> Qdrant vector search with payload filters.
3. Fuse: Reciprocal Rank Fusion, `score = sum(1 / (60 + rank))`.
4. Hydrate: load rows from PostgreSQL (the source of truth); stale index ids are dropped.
5. Rerank the top candidates.
6. Return results with source attribution (id, source type, URL, verification, company).

If Qdrant or embeddings fail, search degrades to keyword-only and reports `degraded: true`.
Question writes re-index best-effort; `POST /retrieval/reindex` rebuilds everything.

## Interview flow

`create` -> ask question 1 (retrieved from the bank, or generated from the resume) -> for each
answer: evaluate with the rubric -> follow up (max 2 per main question in practice mode, 1 in
realistic mode) or ask the next main question -> after `max_questions` main questions, build the
report. Practice mode shows feedback after each answer; realistic mode only at the end.

Reports have separate sections: (1) answer feedback (rubric, labelled AI practice feedback),
(2) improvement plan, (3) communication observations (descriptive speech metrics, not scored),
(4) camera setup observations (never scored).

## Privacy and security

- Passwords hashed with bcrypt; JWT in an httpOnly, SameSite=Lax cookie (also accepted as Bearer).
- Public registration creates candidates only; admins come from the CLI.
- Every per-user resource returns 404 for other users' ids (no probing).
- Resume PDFs: type, magic bytes, size (5 MB) and page (10) limits; processed in memory and not
  stored. Audio: processed in memory and discarded. Camera: processed in the browser; only summary
  ratios are saved, and only with consent.
- Users can delete resumes, interviews and their whole account (cascading deletes).
- Logs contain method, path, status and duration only, never bodies, resumes or secrets.
- Rate limits: auth 10/min per IP, AI endpoints 30/min per user (in-memory, per process).

## Frontend layout (`frontend/src`)

| Folder | Responsibility |
|---|---|
| `app/` | Next.js routes; `(app)/` holds the signed-in pages, one folder per area |
| `components/ui/` | Shared building blocks (buttons, cards, alerts, badges) |
| `components/layout/` | App shell, landing page, notifications |
| `components/auth/` | Login / register form |
| `components/questions/` | Provenance badges, report-answer, topic practice, practice notice |
| `components/assessment/` | Server-synced countdown |
| `components/coding/` | Monaco code editor |
| `components/interview/` | In-browser camera check (MediaPipe face landmarks) and voice recorder |
| `components/admin/` | Question generator and reports panels |
| `components/motion/` | Animated background and AI guide |
| `lib/` | API client, auth context, hooks, utilities |
