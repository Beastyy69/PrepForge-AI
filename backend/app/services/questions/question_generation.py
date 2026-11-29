# ===== Yeh file kya karti hai =====
# Company-pattern practice questions banana aur SAVE karne se pehle sakhti se check karna.
#   - Maths/computable topics: template (question_templates.py) - answer Python calculate karta hai.
#   - Code-output topics: AI code likhta hai, Judge0 sandbox me chala ke ASLI output hi answer banta hai.
#   - Baaki topics: AI question banata hai. Pehle reputable published source me answer dhoondhte hain
#     (mila to wahi key). Nahi mila to AI 2 baar ALAG SE solve karta hai (+ alag model agar set hai).
# Har question: pattern_sources se link, originality check, aur answer_check label.
# Koi bhi check fail -> question save NAHI hota (job log me reason dikhta hai).

"""Company-pattern question generation with strict verification before saving."""

import random
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime
from fractions import Fraction

from pydantic import BaseModel, Field, ValidationError

from app.core.config import settings
from app.db.connection import Database
from app.db.records import Record
from app.repositories.questions import insert_question

# Type names used in hints below (rows are plain Records now).
Company = PatternSource = Record
from app.providers import judge0
from prepforge_ai.providers import nvidia
from prepforge_ai.providers.text import content_words
from app.services.questions import answer_verification as av
from prepforge_ai.originality import check_originality
from app.services.questions.question_templates import TEMPLATES, generate_from_template, style_for

BANNED_OPTIONS = {"all of the above", "none of the above", "both a and b", "cannot be determined"}
LETTERS = "ABCD"
# In topics ka answer = code ko sandbox me chala ke aaya asli output.
CODE_TOPICS = {"C programming output", "Code output", "Pointers and memory"}
LICENSE_NOTE = (
    "Original practice question written to match a publicly reported test pattern. Not an actual past question."
)


# ---------- data ----------

@dataclass
class Candidate:
    question_text: str
    options: list[str]
    correct_option_index: int
    explanation: str
    numeric_answer: float | None = None


@dataclass
class GenerationResult:
    method: str
    saved_ids: list[int] = field(default_factory=list)
    rejected: list[dict] = field(default_factory=list)
    held_for_admin: list[int] = field(default_factory=list)  # sources disagreed -> hidden + admin queue


class _AIQuestion(BaseModel):
    question: str = Field(min_length=15, max_length=2500)
    options: list[str] = Field(min_length=4, max_length=4)
    correct_index: int = Field(ge=0, le=3)
    explanation: str = Field(min_length=10, max_length=2000)
    numeric_answer: float | None = None


class _AIBatch(BaseModel):
    questions: list[_AIQuestion]


class _CodeQuestion(BaseModel):
    language: str
    code: str = Field(min_length=10, max_length=3000)
    options: list[str] = Field(min_length=4, max_length=4)
    correct_index: int = Field(ge=0, le=3)
    explanation: str = Field(min_length=10, max_length=2000)


class _CodeBatch(BaseModel):
    questions: list[_CodeQuestion]


# ---------- helpers ----------

def find_topic(company: Company, topic: str) -> dict | None:
    """Company topic map me topic dhoondo -> {section, category, topic}."""
    for section in (company.topic_map or {}).get("sections", []):
        for t in section.get("topics", []):
            if t.lower() == topic.lower():
                return {"section": section["name"], "category": section["category"], "topic": t}
    return None


def method_for(topic: str) -> str:
    if topic in TEMPLATES:
        return "template"
    if topic in CODE_TOPICS:
        return "code"
    return "ai"


def similar_to_label(company: Company, topic: str) -> str:
    test = (company.topic_map or {}).get("test_name") or company.name
    return f"{test} · {topic}"


def pattern_sources_for(db: Database, company: Company, topic: str, section: str | None) -> list[PatternSource]:
    """Topic-specific evidence pehle, phir section-level, phir poore test ka - max 3."""
    # This topic's sources, plus sources without a topic (whole test / whole section).
    rows = [Record(r) for r in db.fetch_all(
        """
        SELECT id, company_id, topic, section, source_url, source_title, date_accessed, summary, confidence,
               observed, created_at
        FROM pattern_sources
        WHERE company_id = %(company_id)s
          AND (lower(topic) = %(topic)s OR topic IS NULL)
        ORDER BY id
        """,
        {"company_id": company.id, "topic": topic.lower()},
    )]

    def rank(p: PatternSource) -> int:
        if p.topic and p.topic.lower() == topic.lower():
            return 0
        if p.section and section and p.section == section:
            return 1
        if p.section is None:
            return 2
        return 9

    ranked = sorted((p for p in rows if rank(p) < 9), key=lambda p: (rank(p), p.confidence != "official", p.id))
    return ranked[:3]


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def _first_number(text: str) -> float | None:
    m = re.search(r"-?\d[\d,]*(?:\.\d+)?(?:/\d+)?", text)
    if not m:
        return None
    raw = m.group(0).replace(",", "")
    try:
        return float(Fraction(raw))
    except (ValueError, ZeroDivisionError):
        return None


def check_structure(c: Candidate) -> str | None:
    """None = theek hai, warna reject ka reason."""
    if len(c.options) != 4:
        return "needs exactly 4 options"
    normed = [_norm(o) for o in c.options]
    if any(not o for o in normed):
        return "empty option"
    if len(set(normed)) != 4:
        return "duplicate options"
    if any(o in BANNED_OPTIONS for o in normed):
        return "uses all/none-of-the-above style option"
    if not 0 <= c.correct_option_index < 4:
        return "invalid correct index"
    if len(c.question_text.strip()) < 15:
        return "question too short"
    if len(c.explanation.strip()) < 10:
        return "missing explanation"
    return None


def check_numeric(c: Candidate) -> str | None:
    """Generator ne number diya ho to sahi option ka number usse match hona chahiye."""
    if c.numeric_answer is None:
        return None
    opt_value = _first_number(c.options[c.correct_option_index])
    if opt_value is None:
        return None
    if abs(opt_value - c.numeric_answer) > max(0.01, abs(c.numeric_answer) * 0.001):
        return f"numeric answer {c.numeric_answer} does not match keyed option '{c.options[c.correct_option_index]}'"
    return None


def is_duplicate(db: Database, text: str, topic: str, batch: list[str]) -> bool:
    """Same topic me same ya ~same question pehle se hai? (exact ya 80%+ words common)"""
    norm = _norm(text)
    words = content_words(text)
    nums = sorted(re.findall(r"\d+(?:\.\d+)?", text))
    existing = [r["question_text"] for r in db.fetch_all(
        "SELECT question_text FROM questions WHERE lower(topic) = %(topic)s", {"topic": topic.lower()}
    )]
    for other in list(existing) + batch:
        if _norm(other) == norm:
            return True
        # Alag numbers = alag question (maths me sirf numbers badalte hain)
        if sorted(re.findall(r"\d+(?:\.\d+)?", other)) != nums:
            continue
        ow = content_words(other)
        if words and ow and len(words & ow) / len(words | ow) >= 0.8:
            return True
    return False


# ---------- AI ----------

GEN_SYSTEM = (
    "You write high-quality multiple-choice practice questions for Indian campus placement and tech hiring "
    "preparation. Questions must be original (never copy a real, leaked or published test question), unambiguous, "
    "and have exactly one correct option. Reply with ONLY a JSON object."
)


def _style_block(evidence: list[PatternSource]) -> str:
    lines = [f"- {p.summary}" + (f" (format: {p.observed.get('format')})" if (p.observed or {}).get("format") else "")
             for p in evidence]
    return "\n".join(lines) or "- (no evidence recorded)"


def ai_generate(company: Company, section: str, topic: str, difficulty: str, count: int, avoid: list[str],
                evidence: list[PatternSource] | None = None) -> list[Candidate]:
    test = (company.topic_map or {}).get("test_name") or company.name
    avoid_block = "\n".join(f"- {a[:160]}" for a in avoid[:15]) or "- (none)"
    prompt = f"""Write {count} multiple-choice questions on the topic "{topic}" ({section} section).
Match the style, format, length and difficulty that public sources report for the {company.name} {test}
assessment. Publicly reported pattern (style guidance only - these are summaries, not questions):
{_style_block(evidence or [])}
Difficulty: {difficulty}.
Rules:
- Original wording and values; do NOT reproduce any specific real, leaked or published question.
- Exactly 4 options, exactly ONE correct. Never use "All of the above", "None of the above" or "Cannot be determined".
- All facts must be correct and the question must be self-contained (include any passage/data/code needed).
- explanation: short step-by-step reasoning that proves the correct option.
- numeric_answer: the final numeric value if the answer is a number, otherwise null.
Do not repeat these existing questions:
{avoid_block}
JSON shape: {{"questions": [{{"question": str, "options": [str, str, str, str], "correct_index": 0-3,
"explanation": str, "numeric_answer": number|null}}]}}"""
    reply = nvidia.chat(
        [{"role": "system", "content": GEN_SYSTEM}, {"role": "user", "content": prompt}],
        max_tokens=min(900 * count + 300, 8000),
        temperature=0.7,
    )
    try:
        batch = _AIBatch.model_validate(nvidia.extract_json(reply))
    except ValidationError as exc:
        raise nvidia.ProviderError("Generator returned invalid JSON shape") from exc
    return [
        Candidate(q.question.strip(), [o.strip() for o in q.options], q.correct_index, q.explanation.strip(), q.numeric_answer)
        for q in batch.questions
    ]


def ai_generate_code(company: Company, topic: str, difficulty: str, count: int, avoid: list[str],
                     evidence: list[PatternSource] | None = None) -> list[dict]:
    """Code-output questions: AI sirf code + options likhta hai; answer sandbox decide karta hai."""
    test = (company.topic_map or {}).get("test_name") or company.name
    lang_hint = "C" if topic in ("C programming output", "Pointers and memory") else "C, Java or Python"
    avoid_block = "\n".join(f"- {a[:160]}" for a in avoid[:10]) or "- (none)"
    prompt = f"""Write {count} "what is the output of this code" multiple-choice questions on "{topic}" in {lang_hint},
in the style publicly reported for the {company.name} {test} assessment:
{_style_block(evidence or [])}
Difficulty: {difficulty}.
Rules:
- Original code (do not copy any published or leaked question). 6-25 lines, a COMPLETE program with main()
  (or a Python script) that compiles and runs without input and prints a short output.
- Deterministic: no undefined behaviour, no randomness, no time, no input, no platform-dependent sizes.
- Exactly 4 distinct options, one of which is the exact printed output.
- language must be one of: c, java, python.
Do not repeat:
{avoid_block}
JSON shape: {{"questions": [{{"language": "c"|"java"|"python", "code": str, "options": [str, str, str, str],
"correct_index": 0-3, "explanation": str}}]}}"""
    reply = nvidia.chat(
        [{"role": "system", "content": GEN_SYSTEM}, {"role": "user", "content": prompt}],
        max_tokens=min(1000 * count + 300, 8000),
        temperature=0.7,
    )
    try:
        batch = _CodeBatch.model_validate(nvidia.extract_json(reply))
    except ValidationError as exc:
        raise nvidia.ProviderError("Generator returned invalid JSON shape") from exc
    return [q.model_dump() for q in batch.questions]


def ai_solve(c: Candidate, seed: int, model: str | None = None) -> int | None:
    """AI se question ALAG SE solve karwao (answer key bataye bina, options shuffle karke).
    Original option index lautata hai, ya None agar AI ko ek sahi option nahi mila."""
    order = list(range(4))
    random.Random(seed).shuffle(order)
    shown = [c.options[i] for i in order]
    prompt = (
        "Solve this multiple-choice question carefully and check your work.\n\n"
        + c.question_text + "\n\n"
        + "\n".join(f"{LETTERS[i]}. {o}" for i, o in enumerate(shown))
        + '\n\nIf exactly one option is correct reply {"answer": "A"|"B"|"C"|"D"}. '
        'If no option or more than one option is correct reply {"answer": "X"}. Reply with ONLY the JSON.'
    )
    kwargs = {"model": model} if model else {}
    reply = nvidia.chat([{"role": "user", "content": prompt}], max_tokens=6000, temperature=0,
                        reasoning_effort="medium", **kwargs)
    letter = str(nvidia.extract_json(reply).get("answer", "X")).strip().upper()[:1]
    if letter not in LETTERS:
        return None
    return order[LETTERS.index(letter)]


def _safe_solve(c: Candidate, seed: int, model: str | None = None) -> int | None:
    try:
        return ai_solve(c, seed, model)
    except nvidia.ProviderError:
        return -1


def precheck(c: Candidate) -> tuple[bool, dict]:
    checks: dict = {}
    reason = check_structure(c)
    checks["structure"] = "pass" if reason is None else f"fail: {reason}"
    if reason:
        return False, checks
    reason = check_numeric(c)
    checks["numeric_answer"] = "pass" if reason is None else f"fail: {reason}"
    return reason is None, checks


def verify_ai(c: Candidate) -> tuple[bool, dict]:
    """2 independent solves (alag shuffle) + verifier model (agar set). Sab ko key se match karna chahiye."""
    ok, checks = precheck(c)
    if not ok:
        return False, checks
    runs: list[tuple[str, int, str | None]] = [
        ("independent_solve_1", random.randint(1, 10**9), None),
        ("independent_solve_2", random.randint(1, 10**9), None),
    ]
    if av.verifier_model():
        runs.append(("independent_solve_3_other_model", random.randint(1, 10**9), av.verifier_model()))
    with ThreadPoolExecutor(max_workers=len(runs)) as pool:
        results = list(pool.map(lambda r: _safe_solve(c, r[1], r[2]), runs))
    for (name, _, _), got in zip(runs, results, strict=True):
        if got == c.correct_option_index:
            checks[name] = "pass"
        else:
            ok = False
            checks[name] = (
                "fail: solver found no single correct option" if got is None
                else f"fail: solver chose '{c.options[got]}'" if got >= 0
                else "fail: solver error"
            )
    return ok, checks


# ---------- main entry ----------

def generate_for_topic(
    db: Database,
    company: Company,
    topic: str,
    difficulty: str,
    count: int,
    progress=lambda msg: None,
    batch_id: int | None = None,
    is_active: bool = True,
) -> GenerationResult:
    """batch_id/is_active: next-batch builds into a 'building' batch (inactive until activation).
    Default: the question joins the current active batch."""
    found = find_topic(company, topic)
    if found is None:
        raise ValueError(f"Topic '{topic}' is not in {company.name}'s topic map")
    method = method_for(found["topic"])
    result = GenerationResult(method=method)
    label = similar_to_label(company, found["topic"])
    accepted_texts: list[str] = []
    now = datetime.now(UTC).isoformat()
    evidence = pattern_sources_for(db, company, found["topic"], found["section"])
    references = [p.summary for p in evidence]  # never contains source question text, but check anyway

    def save(c: Candidate, category: str, generator: str, checks: dict, answer_check: str,
             extra: dict | None = None, hidden: bool = False) -> Record:
        question_id = insert_question(db, dict(
            question_text=c.question_text,
            topic=found["topic"],
            difficulty=difficulty,
            category=category,
            question_type="mcq",
            options=c.options,
            correct_option_index=c.correct_option_index,
            explanation=c.explanation,
            company_id=company.id,
            source_type="ai_generated",  # templates are machine-generated too (migration 0005)
            source_name="PrepForge code template" if method == "template" else "PrepForge AI generator (NVIDIA)",
            is_active=is_active and not hidden,
            **({"batch_id": batch_id} if batch_id is not None else {}),
            verification_status="unverified",  # auto-checked; admin marks verified only after a review
            license_note=LICENSE_NOTE,
            similar_to=label,
            answer_check=answer_check,
            is_hidden=hidden,
            generation_meta={
                "generator": generator, "checks": checks, "generated_at": now, "company": company.slug,
                "pattern_source_ids": [p.id for p in evidence], **(extra or {}),
            },
            tags=["generated", f"company:{company.slug}"],
        ))
        # Link the question to its pattern evidence (one row per source in the join table).
        if evidence:
            db.execute(
                """
                INSERT INTO question_pattern_sources (question_id, pattern_source_id)
                SELECT %(question_id)s, source_id FROM unnest(%(source_ids)s::int[]) AS source_id
                """,
                {"question_id": question_id, "source_ids": [p.id for p in evidence]},
            )
        q = Record(id=question_id)
        if not hidden:
            result.saved_ids.append(q.id)
        accepted_texts.append(c.question_text)
        return q

    def reject(text: str, reason: str) -> None:
        result.rejected.append({"question": text[:300], "reason": reason})
        progress(f"rejected: {reason}")

    # ---- a) templates: answer calculated by code ----
    if method == "template":
        rng = random.Random()
        style = style_for(company.slug)
        attempts = 0
        while len(result.saved_ids) < count and attempts < count * 6:
            attempts += 1
            g = generate_from_template(found["topic"], difficulty, rng, style)
            c = Candidate(g.question_text, g.options, g.correct_option_index, g.explanation)
            reason = check_structure(c) or check_originality(c.question_text, references)
            if reason:
                reject(c.question_text, reason)
                continue
            if is_duplicate(db, c.question_text, found["topic"], accepted_texts):
                continue  # same numbers dobara aa gaye - chupchap naya banao
            save(c, g.category, f"template:{TEMPLATES[found['topic']].__name__}",
                 {"structure": "pass", "originality": "pass",
                  "computed_answer": "pass (answer calculated exactly by Python)", "duplicate": "pass"},
                 "code_computed")
            progress(f"saved {len(result.saved_ids)}/{count}")
        return result

    if settings.llm_provider != "nvidia" or not settings.nvidia_api_key:
        raise RuntimeError("AI generation needs LLM_PROVIDER=nvidia and NVIDIA_API_KEY")

    # ---- a) code-output: answer = real output from the sandbox ----
    if method == "code":
        if not judge0.available():
            raise RuntimeError("Code-output questions need the Judge0 sandbox (JUDGE0_URL) to verify answers")
        rounds = 0
        while len(result.saved_ids) < count and rounds < 4:
            rounds += 1
            need = min(count - len(result.saved_ids), 5)
            progress(f"generating {need} code question(s)...")
            try:
                items = ai_generate_code(company, found["topic"], difficulty, need, accepted_texts, evidence)
            except nvidia.ProviderError as exc:
                reject("(generation call)", str(exc))
                continue
            for item in items:
                if len(result.saved_ids) >= count:
                    break
                lang = item["language"].lower().strip()
                text = av.code_question_text(lang, item["code"].strip("\n"))
                if is_duplicate(db, text, found["topic"], accepted_texts):
                    reject(text, "duplicate of an existing question")
                    continue
                reason = check_originality(text, references)
                if reason:
                    reject(text, reason)
                    continue
                progress("running the code in the sandbox...")
                run = av.run_code(lang, item["code"])
                if not run.ok:
                    reject(text, run.reason)
                    continue
                options = list(item["options"])
                ai_key = item["correct_index"]
                real = av.match_output(options, run.output)
                extra: dict = {"sandbox_output": run.output[:500]}
                if real is None:
                    # Asli output kisi option me nahi - AI wale (galat) key option ko asli output se badlo.
                    extra["disagreement"] = {"ai_answer": options[ai_key], "code_output": run.output[:200],
                                             "resolution": "keyed option replaced by real output"}
                    options[ai_key] = run.output
                    real = ai_key
                elif real != ai_key:
                    extra["disagreement"] = {"ai_answer": options[ai_key], "code_output": run.output[:200],
                                             "resolution": "code output wins"}
                explanation = item["explanation"]
                if real != ai_key:
                    try:
                        explanation = av.rewrite_explanation(text, options[real])
                    except nvidia.ProviderError as exc:
                        reject(text, f"could not rewrite explanation for the corrected key: {exc}")
                        continue
                c = Candidate(text, options, real, explanation)
                reason = check_structure(c)
                if reason:
                    reject(text, reason)
                    continue
                save(c, found["category"], f"nvidia:{settings.nvidia_chat_model}+judge0",
                     {"structure": "pass", "originality": "pass", "duplicate": "pass",
                      "code_execution": f"pass (ran in Judge0 sandbox as {lang}; real output is the key)"},
                     "code_executed", extra)
                progress(f"saved {len(result.saved_ids)}/{count}")
        return result

    # ---- b) published source / c) AI-only ----
    rounds = 0
    while len(result.saved_ids) < count and rounds < 4:
        rounds += 1
        need = min(count - len(result.saved_ids), 5)
        avoid = list(
            r["question_text"] for r in db.fetch_all(
                "SELECT question_text FROM questions WHERE lower(topic) = %(topic)s LIMIT 15",
                {"topic": found["topic"].lower()},
            )
        ) + accepted_texts
        progress(f"generating {need} question(s) with {settings.nvidia_chat_model}...")
        try:
            candidates = ai_generate(company, found["section"], found["topic"], difficulty, need, avoid, evidence)
        except nvidia.ProviderError as exc:
            reject("(generation call)", str(exc))
            continue
        for c in candidates:
            if len(result.saved_ids) >= count:
                break
            if is_duplicate(db, c.question_text, found["topic"], accepted_texts):
                reject(c.question_text, "duplicate of an existing question")
                continue
            reason = check_originality(c.question_text, references)
            if reason:
                reject(c.question_text, reason)
                continue
            ok, checks = precheck(c)
            if not ok:
                reject(c.question_text, "; ".join(f"{k}: {v}" for k, v in checks.items() if v != "pass"))
                continue
            progress("looking for a published answer...")
            verdict = av.lookup_published_answer(found["topic"], c.question_text, c.options, c.correct_option_index)
            reason = check_originality(c.question_text, verdict.texts)  # fetched text: memory only
            if reason:
                reject(c.question_text, f"{reason} (published source)")
                continue
            extra: dict = {}
            if verdict.status == "conflict":
                # Do reputable sources alag answer de rahe hain -> publish nahi, admin queue me.
                checks["published_source"] = f"conflict: {verdict.note}"
                q = save(c, found["category"], f"nvidia:{settings.nvidia_chat_model}", checks, "ai_checked",
                         {"source_conflict": verdict.sources}, hidden=True)
                db.execute(
                    """
                    INSERT INTO question_reports (question_id, kind, status, reason)
                    VALUES (%(question_id)s, 'source_conflict', 'open', %(reason)s)
                    """,
                    {"question_id": q.id, "reason": f"Published sources disagree: {verdict.note}"[:2000]},
                )
                result.held_for_admin.append(q.id)
                reject(c.question_text, f"published sources disagree - held for admin review (question {q.id})")
                continue
            if verdict.status == "found":
                src = next(s for s in verdict.sources if s["answer_index"] == verdict.answer_index)
                extra["answer_source"] = {"title": src["title"], "url": src["url"]}
                extra["sources_checked"] = verdict.sources
                if verdict.answer_index != c.correct_option_index:
                    extra["disagreement"] = {"ai_answer": c.options[c.correct_option_index],
                                             "source_answer": c.options[verdict.answer_index],
                                             "resolution": "published source wins"}
                    try:
                        c.explanation = av.rewrite_explanation(c.question_text, c.options[verdict.answer_index])
                    except nvidia.ProviderError as exc:
                        reject(c.question_text, f"could not rewrite explanation for the corrected key: {exc}")
                        continue
                    c.correct_option_index = verdict.answer_index
                checks["published_source"] = f"pass ({src['title']})"
                checks["duplicate"] = "pass"
                checks["originality"] = "pass"
                save(c, found["category"], f"nvidia:{settings.nvidia_chat_model}", checks, "published_source", extra)
                progress(f"saved {len(result.saved_ids)}/{count}")
                continue
            # c) no published answer -> independent AI solves must all agree
            progress("no published answer found; checking with independent solves...")
            ok, checks = verify_ai(c)
            if not ok:
                reject(c.question_text, "; ".join(f"{k}: {v}" for k, v in checks.items() if v != "pass"))
                continue
            checks["published_source"] = f"none found ({verdict.note or 'no source clearly answered it'})"
            checks["duplicate"] = "pass"
            checks["originality"] = "pass"
            save(c, found["category"], f"nvidia:{settings.nvidia_chat_model}", checks, "ai_checked", extra)
            progress(f"saved {len(result.saved_ids)}/{count}")
    return result
