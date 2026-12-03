# ===== Yeh file kya karti hai =====
# Seed data database me daalta hai. Baar baar chalao to bhi duplicate nahi banta.
# Chalane ke liye: python -m app.seed.seed

"""Idempotent seeding: safe to run many times. Only the coding bank is kept in sync (added, updated, pruned).

Usage:  python -m app.seed.seed            (development DB)
"""

import hashlib
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import AppMeta, AssessmentTemplate, CodingProblem, CodingTestCase, Company, Question, QuestionBatch
from app.coding_bank import REGISTRY as CODING_BANK, build_tests
from app.db.connection import open_database
from app.seed import companies_data, data
from app.services.interviews import interview_bank
from app.seed.authentic import seed_authentic
from app.seed.patterns import seed_patterns
from app.services.questions.company_mapping import assign_companies


# Jo pehle se hai use chhod do, sirf naya add karo.
def seed_all(db: Session) -> dict[str, int]:
    added = {"companies": 0, "questions": 0, "templates": 0, "coding_problems": 0}

    companies: dict[str, Company] = {}
    for c in data.COMPANIES:
        existing = db.scalar(select(Company).where(Company.slug == c["slug"]))
        if existing is None:
            existing = Company(**c, pattern_verified=False)
            db.add(existing)
            added["companies"] += 1
        companies[c["slug"]] = existing
    db.flush()

    # 10 companies ke topic maps. Pehle se topic map ho (admin ne edit kiya) to usse nahi chhedte.
    existing_templates = set(db.scalars(select(AssessmentTemplate.name)).all())
    for c in companies_data.COMPANY_TOPICS:
        company = db.scalar(select(Company).where(Company.slug == c["slug"]))
        if company is None:
            company = Company(
                slug=c["slug"],
                name=c["name"],
                description=c["description"],
                official_careers_url=c["official_careers_url"],
                pattern_notes=c["topic_map"]["sources_note"],
                pattern_verified=False,
            )
            db.add(company)
            added["companies"] += 1
        if company.topic_map is None:
            company.topic_map = c["topic_map"]
        companies[c["slug"]] = company
        db.flush()
        # Har company ka ek practice test (uske sections se). Naam se check, duplicate nahi.
        tname = f"{c['name']}-style Practice Test"
        if tname not in existing_templates and not any(t["company"] == c["slug"] for t in data.TEMPLATES):
            db.add(
                AssessmentTemplate(
                    name=tname,
                    description=f"Practice set following topics reported for the {c['topic_map']['test_name']}.",
                    company_id=company.id,
                    sections=[
                        {"name": s["name"], "category": s["category"], "num_questions": 5, "duration_seconds": 480}
                        for s in c["topic_map"]["sections"]
                    ],
                    marks_correct=1.0,
                    negative_marks=0.0,
                    pattern_verified=False,
                )
            )
            added["templates"] += 1
    db.flush()

    # Researched patterns + source evidence (13 companies). Topic maps isi se update hote hain.
    for k, v in seed_patterns(db).items():
        added[k] = added.get(k, 0) + v

    # Batch 1: seed ka data isi batch me jaata hai (pehle se active batch ho to wahi).
    batch = db.scalar(select(QuestionBatch).where(QuestionBatch.status == "active"))
    if batch is None:
        batch = QuestionBatch(batch_number=(db.scalar(select(func.max(QuestionBatch.batch_number))) or 0) + 1,
                              status="active", size_target=settings.question_batch_size,
                              target_ai_ratio=settings.question_pool_ai_ratio,
                              utilization_threshold=settings.question_batch_threshold,
                              activated_at=func.now(), meta={"origin": "seed"})
        db.add(batch)
        db.flush()
        added["batches"] = 1

    all_companies = [{"id": c.id, "slug": c.slug, "topic_map": c.topic_map} for c in db.scalars(select(Company))]
    existing_texts = set(db.scalars(select(Question.question_text)).all())
    new_seed = [q for q in data.QUESTIONS if q["question_text"] not in existing_texts]
    # Bina company wale seed questions -> sabse sahi company (topic/category se). Koi blank company nahi.
    blanks = [{"id": i, "topic": q["topic"], "category": q["category"]} for i, q in enumerate(new_seed) if not q["company"]]
    counts = dict(db.execute(select(Question.company_id, func.count()).group_by(Question.company_id)).all())
    mapped = assign_companies(blanks, all_companies, counts)
    slug_of = {c["id"]: c["slug"] for c in all_companies}
    for i, q in enumerate(new_seed):
        payload = {k: v for k, v in q.items() if k not in ("company", "tags")}  # tags are set below
        slug = q["company"] or slug_of.get(mapped.get(i))
        company = companies.get(slug) or db.scalar(select(Company).where(Company.slug == slug))
        if company is None:
            continue  # no companies at all (cannot happen after the loops above)
        db.add(
            Question(
                **payload,
                company_id=company.id,
                # AI (Claude) ne likhe, kisi insaan ne review nahi kiye - isliye honest label.
                source_type="ai_generated",
                source_name="PrepForge seed (AI-written)",
                verification_status="unverified",
                license_note="AI-written practice question (PrepForge seed). Not a past recruitment question.",
                batch_id=batch.id,
                is_active=True,
                tags=list(q.get("tags") or []) + ([] if q["company"] else ["company-backfilled"]),
            )
        )
        existing_texts.add(q["question_text"])
        added["questions"] += 1

    # Authentic (source-attributed) questions - har company ke liye.
    added["authentic_questions"] = seed_authentic(db, batch.id)

    existing_templates = set(db.scalars(select(AssessmentTemplate.name)).all())
    for t in data.TEMPLATES:
        if t["name"] in existing_templates:
            continue
        company = companies.get(t["company"]) if t["company"] else None
        db.add(
            AssessmentTemplate(
                name=t["name"],
                description=t["description"],
                company_id=company.id if company else None,
                sections=t["sections"],
                marks_correct=t["marks_correct"],
                negative_marks=t["negative_marks"],
                pattern_verified=False,
            )
        )
        added["templates"] += 1

    added.update(seed_coding_bank(db, companies))

    db.commit()
    # Separate interview question bank: authentic library + the first 60:40 batch of every category.
    with open_database() as idb:
        added.update(interview_bank.seed_library(idb))
    return added


# Coding bank (app/coding_bank): 100 verified problems -> coding_problems + coding_test_cases.
# Naya problem add hota hai, badla hua problem update hota hai (tests bhi), bank se hataya gaya problem DB se hatta hai.
def seed_coding_bank(db: Session, companies: dict[str, Company]) -> dict[str, int]:
    out = {"coding_problems": 0, "coding_problems_updated": 0, "coding_problems_removed": 0}
    existing = {cp.slug: cp for cp in db.scalars(select(CodingProblem))}
    for slug, cp in existing.items():
        # problems made with the admin AI generator are not part of the bank file: never prune those
        if slug not in CODING_BANK and cp.source_type != "ai_generated_admin":
            db.delete(cp)  # old problem no longer in the verified bank (its submissions go with it)
            out["coding_problems_removed"] += 1
    db.flush()
    for slug, bp in CODING_BANK.items():
        company = companies.get(bp.company) if bp.company else None
        fields = {
            "title": bp.title, "statement": bp.statement, "input_format": bp.input_format,
            "output_format": bp.output_format, "constraints": "\n".join(bp.constraints),
            "difficulty": bp.difficulty, "topic": bp.topic, "company_id": company.id if company else None,
            "source_type": "authentic_classic" if bp.origin == "authentic" else "ai_generated_original",
            "starter_code": dict(data.STARTER), "time_limit_seconds": bp.time_limit, "memory_limit_kb": 128000,
            "origin": bp.origin, "source_name": bp.source_name, "source_url": bp.source_url,
            "examples": [{"input": e.input, "output": e.output, "explanation": e.explanation} for e in bp.examples],
            "hints": list(bp.hints), "tags": list(bp.tags),
        }
        tests = build_tests(bp)
        cp = existing.get(slug)
        if cp is None:
            cp = CodingProblem(slug=slug, **fields)
            db.add(cp)
            out["coding_problems"] += 1
        else:
            changed = any(getattr(cp, k) != v for k, v in fields.items())
            for k, v in fields.items():
                setattr(cp, k, v)
            stored = [(t.input_data, t.expected_output, t.is_hidden)
                      for t in sorted(cp.test_cases, key=lambda t: t.position)]
            if stored == tests:
                out["coding_problems_updated"] += changed
                continue
            cp.test_cases.clear()
            db.flush()
            out["coding_problems_updated"] += 1
        for i, (inp, exp, hidden) in enumerate(tests):
            cp.test_cases.append(CodingTestCase(position=i, input_data=inp, expected_output=exp, is_hidden=hidden))
    db.flush()
    return out


# Deploy pe chalta hai (render.yaml startCommand): DB ka coding bank code wale bank jaisa ho, yeh pakka karo.
# Bank ki files ka fingerprint app_meta me save hota hai; kuch nahi badla to ~7s ka test build skip.
# Fingerprint same ho par DB me authentic/AI problems ginti me kam hon (jaise purana DB), tab bhi sync hota hai.
FINGERPRINT_KEY = "coding_bank_fingerprint"


def coding_bank_fingerprint() -> str:
    app_dir = Path(__file__).resolve().parents[1]
    files = sorted((app_dir / "coding_bank").glob("*.py")) + [app_dir / "seed" / "seed.py", app_dir / "seed" / "data.py"]
    digest = hashlib.sha256()
    for f in files:
        digest.update(f.name.encode())
        digest.update(f.read_bytes())
    return digest.hexdigest()


def sync_coding_bank(db: Session, force: bool = False) -> dict:
    fingerprint = coding_bank_fingerprint()
    stored = db.get(AppMeta, FINGERPRINT_KEY)
    want = {o: sum(p.origin == o for p in CODING_BANK.values()) for o in ("authentic", "ai_generated")}
    have = dict(db.execute(
        select(CodingProblem.origin, func.count()).where(CodingProblem.slug.in_(list(CODING_BANK)))
        .group_by(CodingProblem.origin)
    ).all())
    in_sync = stored is not None and stored.value == fingerprint and all(have.get(o, 0) == n for o, n in want.items())
    if in_sync and not force:
        return {"status": "up_to_date", **{f"bank_{o}": n for o, n in want.items()}}
    companies = {c.slug: c for c in db.scalars(select(Company))}
    result = seed_coding_bank(db, companies)
    if stored is None:
        db.add(AppMeta(key=FINGERPRINT_KEY, value=fingerprint))
    else:
        stored.value = fingerprint
        stored.updated_at = func.now()
    db.commit()
    return {"status": "synced", **result, **{f"bank_{o}": n for o, n in want.items()}}


# Command line se chalane pe yeh hissa chalta hai.
if __name__ == "__main__":
    from app.core.config import settings
    from app.db.session import SessionLocal

    with SessionLocal() as session:
        result = seed_all(session)
    print(f"Seeded database '{settings.database_name}': {result}")
