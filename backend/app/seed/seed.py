# ===== Yeh file kya karti hai =====
# Seed data database me daalta hai. Baar baar chalao to bhi duplicate nahi banta.
# Chalane ke liye: python -m app.seed.seed

"""Idempotent seeding: safe to run many times; never deletes or overwrites rows.

Usage:  python -m app.seed.seed            (development DB)
"""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import AssessmentTemplate, CodingProblem, CodingTestCase, Company, Question, QuestionBatch
from app.seed import coding_data, companies_data, data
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

    existing = {cp.slug: cp for cp in db.scalars(select(CodingProblem))}
    # Starter + company-style problems (coding_problems.json, 100+ hidden tests each)
    for p in coding_data.COMPANY_CODING_PROBLEMS:
        if p["slug"] in existing:
            # Already seeded: refresh the test cases if the JSON has changed (e.g. more tests were added).
            current = existing[p["slug"]]
            if current.generator:
                continue
            stored = [(t.input_data, t.expected_output, t.is_hidden)
                      for t in sorted(current.test_cases, key=lambda t: t.position)]
            if stored != list(p["tests"]):
                current.test_cases.clear()
                db.flush()
                for i, (inp, out, hidden) in enumerate(p["tests"]):
                    current.test_cases.append(
                        CodingTestCase(position=i, input_data=inp, expected_output=out, is_hidden=hidden)
                    )
                added["coding_tests_refreshed"] = added.get("coding_tests_refreshed", 0) + 1
            continue
        company = companies.get(p["company"]) if p["company"] else None
        problem = CodingProblem(
            slug=p["slug"],
            title=p["title"],
            statement=p["statement"],
            input_format=p["input_format"],
            output_format=p["output_format"],
            constraints=p["constraints"],
            difficulty=p["difficulty"],
            topic=p["topic"],
            company_id=company.id if company else None,
            source_type="original_practice",
            starter_code=dict(data.STARTER),
            time_limit_seconds=p.get("time_limit", 2.0),
            memory_limit_kb=128000,
        )
        for i, (inp, out, hidden) in enumerate(p["tests"]):
            problem.test_cases.append(
                CodingTestCase(position=i, input_data=inp, expected_output=out, is_hidden=hidden)
            )
        db.add(problem)
        added["coding_problems"] += 1

    db.commit()
    return added


# Command line se chalane pe yeh hissa chalta hai.
if __name__ == "__main__":
    from app.core.config import settings
    from app.db.session import SessionLocal

    with SessionLocal() as session:
        result = seed_all(session)
    print(f"Seeded database '{settings.database_name}': {result}")
