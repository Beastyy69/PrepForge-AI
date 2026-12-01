# Question pool: sourcing policy, batches and commands

This covers how the question bank is sourced, how the live pool is kept at about **70% AI-generated / 30%
authentic**, and how it is replaced **in batches**, not one question at a time. The schema arrived in Alembic
migration `0005`.

## Sourcing policy

- **Every question has a company.** `questions.company_id` is `NOT NULL`, so there are no "general" or
  blank-company questions. Migration 0005 mapped the old company-less questions to the most relevant company: the
  same topic in a company's topic map first, then the same section category, then a fixed list per category
  (HR → service companies, behavioural → Amazon/Microsoft/Google/Deloitte, …). These rows carry the tag
  `company-backfilled`.
- **Authentic questions** come only from public material. Each one is an **original paraphrase**, labelled
  *"Inspired by publicly documented interview themes"*. Its `source_url` / `source_name` point to the public page
  that documents the company's test pattern or topic: an official page, a prep guide that aggregates candidate
  reports, or a public interview-experience post. We never copy paid, private or leaked test content. We never
  claim a question "was asked" by a company. We never set a recruitment year or round unless a credible source
  documents it (enforced by `ck_questions_provenance_claims`).
- **Records without reliable provenance** are labelled `ai_generated`, never `authentic`. Migration 0005 tagged
  every existing row this way: the seed questions, the NVIDIA-generated questions and the code-template questions.
- **Answers:**
  - Code templates compute their answers exactly.
  - AI questions pass the generator checks: structure, originality, numeric agreement, published-source lookup or
    two independent shuffled solves.
  - The authentic seed set was checked when it was written. Its maths was worked through, and its code-output
    answers were produced by running the code (Python and gcc).

## Source types and statuses

| Field | Values |
|---|---|
| `source_type` | `ai_generated` (written by an AI model or a code template), `authentic` (source-attributed; `source_url` and `source_name` are required by `ck_questions_authentic_source`) |
| `source_name`, `source_url`, `source_reference` | Attribution. `source_url` may be NULL only for AI-generated rows. `source_reference` explains the link between question and source. |
| `verification_status` | `unverified` (automatic checks only), `reviewed` (checked by a person), `verified` (answer confirmed by an admin), `rejected` (never served) |
| `batch_id`, `is_active` | The batch a question belongs to and whether it is in the live pool. Inactive questions with no batch form the **reserve**. |

The API still accepts the old names `original_practice` (mapped to `ai_generated`) and `official_sample` (mapped to
`authentic`).

## Batch lifecycle

```
reserve (inactive, never served) ──┐
unused questions of the old batch ─┼─► building ─► active ─► completed
AI generator (if configured) ──────┘        (one active batch at a time)
```

- **Utilized** (used) means the question has been given to a user in an assessment attempt (it has an
  `attempt_items` row) **or** a user has answered it in the question bank or company topic practice (it has a
  `practice_answers` row, migration 0009). Utilization = used objective questions in the batch ÷ objective
  questions in the batch. Answering in the bank or practice also marks the question as seen for that user, so tests
  and practice serve it later; the bank lists unseen questions first.
- A new batch is built **only** when the active batch reaches `QUESTION_BATCH_THRESHOLD` (default 90%), or when an
  admin forces it. Questions are never replaced one by one.
- The new batch targets `QUESTION_BATCH_SIZE` questions (default 675) at a 70/30 mix. Each company keeps its share
  from the previous batch. The batch is filled in this order:
  1. unused questions of the current batch
  2. the reserve
  3. new AI questions from the generator (`QUESTION_BATCH_GENERATE_AI`)
  4. unused authentic questions
- Anything that duplicates or near-duplicates a question from an earlier batch is skipped. "Near duplicate" means
  the same normalised text, or at least 80% content-word overlap with the same numbers.
- If authentic questions run short, AI questions are trimmed back to the reserve so the 70/30 ratio still holds.
  A batch below 20% of the target is marked `failed` and the current batch stays active.
- On activation, the old batch is marked `completed` with its final utilization and its served questions are
  retired. The new batch goes live in the same transaction.
- A PostgreSQL advisory lock stops two generation jobs from running at once. Every evaluation, rebalance and
  generation step is written to `question_pool_audit`.
- After each new attempt the engine runs a cheap utilization check. When the threshold is reached it starts one
  background `next-batch` run (`QUESTION_BATCH_AUTO_GENERATE`).

## Selection rules (assessments and practice)

- Only questions that are `is_active`, have a company, are not rejected and not hidden are served.
- Within a pool, the order is:
  1. not yet seen by this user and not yet served to anyone
  2. not yet seen by this user
  3. only when the user has seen the whole pool: seen questions (logged as `pool_fallback_seen`)
- Each section aims for 30% authentic and 70% AI questions. Template variants count as AI. If one side runs short,
  the other fills the gap, and a shortfall is logged.
- No question appears twice in one attempt. If nothing matches a company/topic, the best active question is used
  and the fallback is logged. No one-off question is generated (`QUESTION_POOL_ALLOW_ONE_OFF=false`).

## Commands (PowerShell, from the repository root)

Report: active totals, by company/topic/difficulty, AI vs authentic overall and per company, blank-company count,
batch utilization, verification counts:

```powershell
cd backend; ..\.venv\Scripts\python.exe -m app.cli pool-report; cd ..
```

Rebalance the active batch to 70/30 per company. Extra AI questions move to the reserve; nothing is deleted:

```powershell
cd backend; ..\.venv\Scripts\python.exe -m app.cli pool-rebalance; cd ..
```

Batch list, whether a new batch is due, and recent audit entries:

```powershell
cd backend; ..\.venv\Scripts\python.exe -m app.cli batch-status; cd ..
```

Build the next batch if the threshold is reached (`--force` builds anyway, `--no-ai` skips the AI generator):

```powershell
cd backend; ..\.venv\Scripts\python.exe -m app.cli next-batch; cd ..
```

Add more authentic questions from a JSON list. They are validated, duplicates are skipped, and they go to the
reserve:

```powershell
cd backend; ..\.venv\Scripts\python.exe -m app.cli import-authentic my_questions.json; cd ..
```

Each item: `company` (slug), `topic`, `category`, `difficulty`, `question_text`, `options`, `correct_option_index`,
`explanation`, `source_url`, `source_name`, and optionally `source_reference`.

Seeding (`python -m app.seed.seed`) creates batch 1 if none exists, maps company-less seed questions to a company,
and adds the 203-question authentic set (`app/seed/authentic_data.py`).

Admin API: `GET /admin/question-pool/report`, `GET /admin/question-pool/batches`,
`POST /admin/question-pool/rebalance`, `POST /admin/question-pool/next-batch?force=false`.

## Configuration (`backend/.env`)

| Variable | Default | Meaning |
|---|---|---|
| `QUESTION_BATCH_SIZE` | 675 | Target size of each new batch |
| `QUESTION_BATCH_THRESHOLD` | 0.9 | Utilization at which the next batch is built |
| `QUESTION_POOL_AI_RATIO` | 0.7 | Share of AI-generated questions (the rest are authentic) |
| `QUESTION_BATCH_AUTO_GENERATE` | true | Check utilization after each attempt and build in the background |
| `QUESTION_BATCH_GENERATE_AI` | true | Let next-batch call the AI generator (needs `LLM_PROVIDER=nvidia` + key) |
| `QUESTION_BATCH_GENERATE_AUTHENTIC` | true | When authentic questions run short, let next-batch generate pattern-based authentic ones (needs `QUESTION_BATCH_GENERATE_AI` and the NVIDIA key) |
| `QUESTION_POOL_ALLOW_ONE_OFF` | false | Never create a one-off question when a match is missing |

## Pattern-based authentic generation

Each new batch needs about 200 unused authentic questions (30% of 675). When the reserve and the previous batch
don't have enough, next-batch tops each company up to its authentic target. Authentic generation is stricter than
AI generation in three ways:

| | AI-generated | Authentic (pattern-based) |
|---|---|---|
| Topic | any topic in the company's topic map | only topics an `official` or `multiple_reports` source **names** for this company |
| Prompt | style guidance from pattern summaries | its own prompt: "these public sources list this topic for this test; write at that level and format, in your own words" |
| Answer | code, sandbox, published source, or two AI solves agreeing | **only** calculated by code (`code_computed`), real sandbox output (`code_executed`) or a published source (`published_source`) |

- Documented topics live in `observed.documented_topics` of each pattern source. They were taken by reading each
  source page (29 Nov 2026) and listing only the topics the page names, mapped to topic-map names
  (`DOCUMENTED_TOPICS` in `app/seed/pattern_sources_data.py`). Pages that could not be read list none.
- Only topics whose answer can be made certain are tried: template topics always, code-output topics when a code
  runner is available, other topics only with `ANSWER_SOURCE_PROVIDER=wikipedia` (free) or `brave`.
- Questions are saved as `authentic` with the documented source as `source_url` / `source_name`, an honest
  `source_reference`, the `pattern-generated` tag and links in `question_pattern_sources`. The UI shows them as
  "Pattern-based, auto-generated", not as hand-written authentic questions.
- No website is fetched during generation. To add or refresh sources, edit `pattern_sources_data.py` and run
  `python -m app.cli sync-patterns` (idempotent; adds new sources and refreshes documented topics), or add one with
  `POST /companies/{slug}/pattern-sources`.
- `import-authentic` still works for hand-written questions.

## Limitations

- Pattern-based authentic questions are machine-written. What separates them from AI questions is the documented
  topic, the stronger source and the certain answer. Hand-written authentic questions (`import-authentic`) are
  stronger still.
- Amazon, Google and Microsoft have no template topics, so their authentic questions need
  `ANSWER_SOURCE_PROVIDER`; without it their batches get no new authentic questions and stay smaller.
- Generation takes about 30-60 seconds per AI-checked question, so a full top-up can take hours. It runs in the
  background; on a host that sleeps when idle, it may stop part-way and resume on the next trigger.
- "Authentic" means *source-attributed and interview-level*, not "a real past question". The source documents the
  company's topic or pattern; the wording is ours.
