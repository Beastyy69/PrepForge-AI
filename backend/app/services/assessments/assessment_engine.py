# ===== Yeh file kya karti hai =====
# Timed test ka dimaag (engine). Saare timers SERVER pe chalte hain.
# Har request pe refresh() check karta hai ki time khatam hua ya nahi - browser band ho tab bhi sahi rehta hai.

"""Timed assessment engine. All timers are enforced here, on the server.

Rules:
- Sections run one after another. Each section has its own timer, capped by
  the overall deadline.
- Candidates can move freely between questions of the *current* section only.
- When a section timer expires the next section starts automatically; when the
  last section (or overall timer) expires the attempt is auto-submitted.
- Expiry is evaluated lazily on every request via `refresh()`, using the stored
  deadlines - so it doesn't matter if the browser was closed.
- Time-on-question is measured on the server from "view" events.
"""

import random
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from app.core.errors import AppError
from app.db.connection import Database
from app.db.records import QuestionRecord, Record
from app.repositories import attempts as repo
from app.services.questions import question_pool as pool

# Rows are plain Records (app/db/records.py); these names keep the type hints readable.
AssessmentAttempt = AssessmentTemplate = AttemptItem = AttemptSection = Company = User = Record
Question = QuestionRecord
from app.services.assessments import scoring
# Abhi ka time (tests me isko fake karke time aage badhate hain).
def utcnow() -> datetime:
    return datetime.now(UTC)


# Ek section ka plan.
@dataclass
class SectionSpec:
    name: str
    category: str
    num_questions: int
    duration_seconds: int
    difficulty: str | None = None
    topics: list[str] | None = None  # company pattern ke topics (variants + per-user pool)


# Question ki copy banao jo attempt me save hogi (options user ke liye shuffled).
def _snapshot(q: Question, seed: int = 0) -> dict:
    return pool.question_snapshot(q, seed)


DIFFICULTY_MIX = ["easy", "medium", "medium", "hard"]


# Bina topics wala section: category pool, company wale pehle, user ke unseen pehle.
def _pick_questions(
    db: Database, spec: SectionSpec, company_id: int | None, rng: random.Random, exclude: set[int], user_id: int
) -> list[Question]:
    rows = [q for q in pool.category_pool(db, spec.category, spec.difficulty) if q.id not in exclude]
    if company_id is not None:
        # Company test: sirf us company ke questions (migration 0005 se har question ki company hai).
        rows = [q for q in rows if q.company_id == company_id]
    # ~70% AI / ~30% authentic, unseen-by-user first, then unused-by-anyone first.
    return pool.pick_mixed(db, user_id, rows, spec.num_questions, rng, exclude)


# Company pattern section: har slot ka topic; template topic -> naya variant, baaki -> unseen pool question.
def _fill_topic_section(
    db: Database, spec: SectionSpec, company: Company, rng: random.Random, exclude: set[int], user_id: int
) -> list[tuple[Question | None, str, str]]:
    topics = list(spec.topics or [])
    rng.shuffle(topics)
    out: list[tuple[Question | None, str, str]] = []  # (question, or None = template variant; topic; difficulty)
    # ~30% of the section: authentic questions of this company + section category (unseen first).
    authentic = [q for q in pool.category_pool(db, spec.category, spec.difficulty)
                 if q.company_id == company.id and q.source_type == "authentic"]
    for q in pool.pick_unseen(db, user_id, authentic, pool.authentic_target(spec.num_questions), rng, exclude):
        exclude.add(q.id)
        out.append((q, q.topic, q.difficulty))
    remaining = spec.num_questions - len(out)
    slots = [topics[i % len(topics)] for i in range(remaining)]
    shortfall = 0
    for topic in dict.fromkeys(slots):
        n = slots.count(topic)
        if pool.is_template_topic(topic):
            out += [(None, topic, spec.difficulty or rng.choice(DIFFICULTY_MIX)) for _ in range(n)]
            continue
        ai_pool = [q for q in pool.topic_pool(db, topic, company.id) if q.source_type != "authentic"]
        got = pool.pick_unseen(db, user_id, ai_pool, n, rng, exclude)
        exclude |= {q.id for q in got}
        out += [(q, topic, q.difficulty) for q in got]
        shortfall += n - len(got)
    if shortfall:
        # AI pool abhi chhota: pehle isi section ke template topics, warna category ke company/general questions.
        tmpl = [t for t in topics if pool.is_template_topic(t)]
        pool.logger.info("pool_fallback_topic", extra={"company": company.slug, "section": spec.name,
                                                       "shortfall": shortfall})
        if tmpl:
            out += [(None, tmpl[i % len(tmpl)], spec.difficulty or rng.choice(DIFFICULTY_MIX)) for i in range(shortfall)]
        else:
            legacy = SectionSpec(spec.name, spec.category, shortfall, spec.duration_seconds, spec.difficulty)
            for q in _pick_questions(db, legacy, company.id, rng, exclude, user_id):
                exclude.add(q.id)
                out.append((q, q.topic, q.difficulty))
    rng.shuffle(out)
    return out


# Naya attempt: deadline set, sections banao, questions chuno (har user ke liye alag).
def create_attempt(
    db: Database,
    user: User,
    title: str,
    specs: list[SectionSpec],
    marks_correct: float,
    negative_marks: float,
    template: AssessmentTemplate | None = None,
    company_id: int | None = None,
    now: datetime | None = None,
    seed: int | None = None,
) -> AssessmentAttempt:
    now = now or utcnow()
    seed = seed if seed is not None else random.SystemRandom().randint(1, 2**31 - 1)
    # Seed save hai, isliye same seed = same selection order (reproducible).
    rng = random.Random(seed)

    # INSERT first: attempt.id chahiye (variant seed = user_id + attempt_id + position).
    attempt = repo.insert_attempt(
        db,
        user_id=user.id,
        template_id=template.id if template else None,
        title=title,
        marks_correct=marks_correct,
        negative_marks=negative_marks,
        selection_seed=seed,
        started_at=now,
        deadline_at=now + timedelta(seconds=sum(s.duration_seconds for s in specs)),
    )
    company = pool.company_by_id(db, company_id)
    used: set[int] = set()
    seen_now: list[int] = []
    position = 0
    for index, spec in enumerate(specs):
        section = repo.insert_section(
            db,
            attempt,
            position=index,
            name=spec.name,
            category=spec.category,
            duration_seconds=spec.duration_seconds,
            started_at=now if index == 0 else None,
        )
        if spec.topics and company is not None:
            picks = _fill_topic_section(db, spec, company, rng, used, user.id)
        else:
            picks = [(q, q.topic, q.difficulty) for q in _pick_questions(db, spec, company_id, rng, used, user.id)]
        for q, topic, difficulty in picks:
            if q is None:
                snap = pool.build_variant(company.slug if company else None, topic, difficulty,
                                          pool.variant_seed(user.id, attempt.id, position))
            else:
                used.add(q.id)
                seen_now.append(q.id)
                snap = _snapshot(q, pool.make_seed("attempt", user.id, attempt.id, q.id))
            repo.insert_item(
                db, attempt, section, question_id=q.id if q is not None else None, position=position, snapshot=snap
            )
            position += 1

    empty = [s.name for s in attempt.sections if not any(i.section_id == s.id for i in attempt.items)]
    if empty:
        # The request is not committed, so the rows inserted above are rolled back.
        raise AppError(422, "not_enough_questions", f"No questions available yet for: {', '.join(empty)}")

    pool.mark_seen(db, user.id, seen_now, "assessment")
    # Batch lifecycle: threshold pahuncha to background me agla batch (sirf ek job, lock ke saath).
    from app.services.questions import batches

    try:
        batches.maybe_trigger(db)
    except Exception:  # noqa: BLE001 - pool bookkeeping must never break starting a test
        pool.logger.exception("batch_trigger_failed")
    return attempt


# ---------- timing helpers ----------

# Abhi kaunsa section chal raha hai.
def current_section(attempt: AssessmentAttempt) -> AttemptSection:
    return attempt.sections[attempt.current_section_index]


# Section kab khatam hoga (overall deadline se zyada nahi).
def section_deadline(attempt: AssessmentAttempt, section: AttemptSection) -> datetime:
    assert section.started_at is not None
    return min(section.started_at + timedelta(seconds=section.duration_seconds), attempt.deadline_at)


# Screen pe khule question ka time jodo.
def _accrue(attempt: AssessmentAttempt, until: datetime) -> None:
    """Add elapsed viewing time to the question currently on screen."""
    if attempt.viewing_item_id is None or attempt.viewing_since is None:
        return
    item = next((i for i in attempt.items if i.id == attempt.viewing_item_id), None)
    if item is not None and until > attempt.viewing_since:
        item.time_spent_seconds = round(item.time_spent_seconds + (until - attempt.viewing_since).total_seconds(), 3)
    attempt.viewing_since = until


# Section band karo.
def _close_section(attempt: AssessmentAttempt, section: AttemptSection, at: datetime) -> None:
    _accrue(attempt, at)
    attempt.viewing_item_id = None
    attempt.viewing_since = None
    section.ended_at = at


# Har answer check karo aur marks jodo (submit pe, aur admin ke answer fix ke baad dobara).
def score_attempt(attempt: AssessmentAttempt) -> None:
    correct = wrong = unanswered = 0
    total = 0.0
    for item in attempt.items:
        result = scoring.is_correct(
            scoring.key_from_snapshot(item.snapshot), item.selected_option, item.numeric_response
        )
        item.is_correct = result
        item.marks_awarded = scoring.marks_for(result, attempt.marks_correct, attempt.negative_marks)
        total += item.marks_awarded
        if result is None:
            unanswered += 1
        elif result:
            correct += 1
        else:
            wrong += 1
    attempt.score = round(total, 4)
    attempt.max_score = round(len(attempt.items) * attempt.marks_correct, 4)
    attempt.correct_count = correct
    attempt.wrong_count = wrong
    attempt.unanswered_count = unanswered


# Test khatam: score karo, sections band karo, status set karo.
def _finalize(attempt: AssessmentAttempt, at: datetime, auto: bool) -> None:
    score_attempt(attempt)
    for section in attempt.sections:
        if section.ended_at is None:
            section.ended_at = at
    attempt.submitted_at = at
    attempt.status = "auto_submitted" if auto else "submitted"


# Pichli request ke baad jo timers khatam hue, unhe apply karo (section badlo ya auto-submit).
def refresh(attempt: AssessmentAttempt, now: datetime | None = None) -> None:
    """Apply any timer expiries that happened since the last request."""
    now = now or utcnow()
    while attempt.status == "in_progress":
        section = current_section(attempt)
        deadline = section_deadline(attempt, section)
        if now < deadline:
            return
        _close_section(attempt, section, deadline)
        is_last = attempt.current_section_index >= len(attempt.sections) - 1
        if is_last or deadline >= attempt.deadline_at:
            _finalize(attempt, deadline, auto=True)
            return
        attempt.current_section_index += 1
        current_section(attempt).started_at = deadline


# Question isi attempt ka aur current section ka hona chahiye.
def _require_active_item(attempt: AssessmentAttempt, item_id: int) -> AttemptItem:
    if attempt.status != "in_progress":
        raise AppError(409, "attempt_closed", "This assessment has already been submitted")
    item = next((i for i in attempt.items if i.id == item_id), None)
    if item is None:
        raise AppError(404, "not_found", "Question not found in this attempt")
    if item.section_id != current_section(attempt).id:
        raise AppError(409, "section_closed", "This question is not in the current section")
    return item


# Question khola - time napna shuru.
def view_item(attempt: AssessmentAttempt, item_id: int, now: datetime | None = None) -> AttemptItem:
    now = now or utcnow()
    refresh(attempt, now)
    item = _require_active_item(attempt, item_id)
    _accrue(attempt, now)
    attempt.viewing_item_id = item.id
    attempt.viewing_since = now
    item.visited = True
    return item


# Answer save / clear / mark for review.
def save_answer(
    attempt: AssessmentAttempt,
    item_id: int,
    *,
    selected_option: int | None = None,
    numeric_response: float | None = None,
    clear: bool = False,
    marked_for_review: bool | None = None,
    now: datetime | None = None,
) -> AttemptItem:
    now = now or utcnow()
    refresh(attempt, now)
    item = _require_active_item(attempt, item_id)
    qtype = item.snapshot["question_type"]
    if clear:
        item.selected_option = None
        item.numeric_response = None
        item.answered_at = None
    elif selected_option is not None or numeric_response is not None:
        if qtype == "mcq":
            options = item.snapshot.get("options") or []
            if selected_option is None or not 0 <= selected_option < len(options):
                raise AppError(422, "validation_error", "Invalid option for this question")
            item.selected_option = selected_option
        elif qtype == "numeric":
            if numeric_response is None:
                raise AppError(422, "validation_error", "A numeric answer is required")
            item.numeric_response = numeric_response
        item.answered_at = now
    if marked_for_review is not None:
        item.marked_for_review = marked_for_review
    item.visited = True
    if attempt.viewing_item_id != item.id:
        _accrue(attempt, now)
        attempt.viewing_item_id = item.id
        attempt.viewing_since = now
    return item


# User ne section jaldi khatam kiya.
def next_section(attempt: AssessmentAttempt, now: datetime | None = None) -> None:
    """Candidate finishes the current section early."""
    now = now or utcnow()
    refresh(attempt, now)
    if attempt.status != "in_progress":
        raise AppError(409, "attempt_closed", "This assessment has already been submitted")
    _close_section(attempt, current_section(attempt), now)
    if attempt.current_section_index >= len(attempt.sections) - 1:
        _finalize(attempt, now, auto=False)
        return
    attempt.current_section_index += 1
    current_section(attempt).started_at = now


# Manual submit. Pehle se submit ho to kuch nahi karta.
def submit(attempt: AssessmentAttempt, now: datetime | None = None) -> None:
    now = now or utcnow()
    refresh(attempt, now)
    if attempt.status != "in_progress":
        return  # idempotent: already submitted (manually or by timer)
    _close_section(attempt, current_section(attempt), now)
    _finalize(attempt, now, auto=False)


# Kitne second bache hain.
def remaining_seconds(deadline: datetime, now: datetime) -> int:
    return max(0, int((deadline - now).total_seconds()))
