# Feature checklist

Legend: **Verified** = covered by automated tests and/or exercised in the running app.
**Implemented, not verified** = code exists but could not be exercised here.
**Blocked** = needs credentials, an external service or installation.

| Area | Feature | Status | How it was checked |
|---|---|---|---|
| Foundation | Alembic migrations preserving legacy data | Verified | Upgrade/downgrade round trip on test DB; upgrade on a restored copy of the old `prepforge` DB kept all 6 rows |
| Foundation | Separate dev/test databases, test-DB guard | Verified | Tests assert `current_database()` ends with `_test`; tests roll back |
| Foundation | Seed data (80 AI-written practice questions labelled ai_generated/unverified, 5 coding problems, 13 companies with researched topic maps) | Verified | Idempotent seed run twice |
| Generation | Company topic maps in DB (TCS, Infosys, Accenture, Cognizant, Wipro, Capgemini, Deloitte, HCLTech, NVIDIA, Godrej), editable by admin | Verified | pytest + browser |
| Generation | Maths templates (13 topics) with answers computed exactly; "Similar type" labels | Verified | 3,900 generated questions re-solved by independent formulas in tests; all saved questions audited in the dev DB |
| Generation | NVIDIA generation, saved only if structure, numeric and 2 independent reasoning solves pass | Verified | pytest with a fake model + real NVIDIA run (answers spot-checked by hand) |
| Generation | Admin review (approve / reject-hide) | Verified | pytest + browser |
| Pattern bank | Researched patterns for 13 companies (TCS, Infosys, Accenture, Cognizant, Wipro, Capgemini, Deloitte, HCLTech, NVIDIA, Godrej, Amazon, Microsoft, Google): 39 sources with links in `pattern_sources`; topic maps rebuilt from them; `pattern_verified` only for official pages (TCS, Amazon) | Verified | pytest + seeded dev DB + company page in browser |
| Pattern bank | Templates for every quantitative topic in every company map (27 template topics incl. number system, LCM/HCF, ages, mixtures, mensuration, statistics, DI tables, P&C, logarithms, calendars, direction sense, coding-decoding, bit manipulation, pseudocode output) | Verified | 4,200 new-template questions re-solved independently (brute force, stdlib, a small pseudocode interpreter) + coverage test |
| Pattern bank | Questions linked to pattern sources; "Pattern based on" line, answer-check label, "Answer source" link | Verified | pytest + browser |
| Pattern bank | Originality check (Jaccard > 0.5, number-swap copies), incl. fetched source text | Verified | pytest |
| Pattern bank | Published-source answer lookup (source wins, conflicts held for admin) | Verified with fakes | pytest with fake search + fake model; real Wikipedia/Brave lookups not run (`ANSWER_SOURCE_PROVIDER=none` by default) |
| Pattern bank | Code-output questions verified by running the code (real output is the key) | Verified with a fake Judge0 | pytest; real runs blocked until Judge0 is installed |
| Pattern bank | Per-user variants (seed = user + attempt + position, rebuildable), unseen-first pools, per-user option order | Verified | pytest + browser (company test, practice panel) |
| Pattern bank | AI pools of 50 per company+topic | Not done | Needs NVIDIA credits: `python -m app.cli generate --all --only ai --fill-to 50`; until then empty sections fall back to templates or untagged general questions |
| Reports | Report a wrong answer; 3+ users auto-hide; admin fix re-scores past attempts and notifies reporters; dismiss / reject; template-variant reports | Verified | pytest + browser (report, admin queue, dismiss, notification) |
| Transparency | "Original practice questions / not affiliated" notice on question, assessment, result and company pages; no logos | Verified | browser |
| Auth | Register/login/logout, bcrypt, JWT cookie, roles | Verified | pytest + browser |
| Auth | Rate limiting on auth | Verified | pytest |
| Questions | CRUD (admin), search, filters, pagination, provenance | Verified | pytest + browser |
| Questions | Block past-paper claims on generated questions (API + DB) | Verified | pytest |
| Assessments | Section + overall timers on server, auto-submit, navigation, mark for review | Verified | pytest with a controlled clock + browser |
| Assessments | Negative marking, deterministic scoring, explanations, topic accuracy, time spent | Verified | pytest + browser |
| Interviews | Mock interviewer: one question at a time, follow-ups, no repetition, 8 types, practice/realistic | Verified | pytest + browser |
| Interviews | NVIDIA Nemotron interviewer | Blocked | Needs `NVIDIA_API_KEY`; JSON validation/fallback path is unit-level only |
| Retrieval | Keyword + vector + RRF + rerank + attribution, degraded fallback | Verified (mock embeddings) | pytest |
| Retrieval | NVIDIA embeddings / reranker | Blocked | Needs `NVIDIA_API_KEY` |
| Retrieval | Qdrant server mode | Implemented, not verified | Docker not installed; embedded mode verified |
| Resumes | PDF validation, extraction, section parsing, scanned-PDF message, deletion | Verified | pytest + upload through the web proxy |
| Resumes | OCR for scanned PDFs | Not implemented | Clearly reported to the user |
| Reports | Per-question feedback, improvement plan, separate communication and camera sections | Verified | pytest + browser |
| Camera | Consent, in-browser MediaPipe face landmarks, framing/lighting/visibility, overlay toggle | Implemented, not verified | Needs a real camera; type-checked and built |
| Voice | Mic consent, recording, silence notice, editable transcript, TTS read-aloud | Implemented, not verified | Needs a microphone |
| Voice | Speech-to-text | Blocked | Needs an STT server (`STT_BASE_URL`); unavailable path verified (HTTP 503) |
| Voice | NVIDIA Riva | Not implemented | Requires a gRPC Riva deployment; documented |
| Voice | Speech metrics (WPM, fillers) | Verified | pytest |
| Coding | Monaco editor (local, no CDN), plain-text fallback, 4 languages | Verified | Rendered in browser |
| Coding | Hidden tests never exposed; run/submit/history | Verified | pytest with a fake Judge0 |
| Coding | Real execution via Judge0 | Blocked | Needs Docker + Judge0 |
| Coding | Hints/complexity | Verified (rule-based) | NVIDIA hint path needs a key |
| Analytics | Objective vs AI feedback separated, weak topics, history, charts + table view | Verified | pytest + browser |
| Frontend | All pages, loading/empty/error/offline states, mobile layout, keyboard focus | Verified | Production build, lint, typecheck, browser (desktop + 375px) |
| Frontend | Automated end-to-end tests (Playwright) | Not implemented | Manual browser walkthrough only |
| Delivery | CI workflow (backend tests + frontend build) | Implemented, not verified | Not run on GitHub yet |
| Delivery | Dockerfiles and compose `app` profile | Implemented, not verified | Docker not installed |
