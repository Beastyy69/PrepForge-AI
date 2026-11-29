# ===== Yeh file kya karti hai =====
# Research data (pattern_sources_data.py) ko database me daalna:
#   - pattern_sources rows (duplicate nahi banti)
#   - Company.topic_map ko research se update (research_version se pata chalta hai ki update chahiye ya nahi)
#   - har company ka practice test researched sections/timing se

"""Seed researched company patterns and their source evidence (idempotent)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AssessmentTemplate, Company, PatternSource
from app.seed.pattern_sources_data import ACCESSED, NEW_COMPANIES, PATTERNS, TOPICS_ACCESSED

RESEARCH_VERSION = ACCESSED.isoformat()
PRACTICE_QUESTIONS_PER_SECTION = 5


def practice_sections(pattern: dict) -> list[dict]:
    """Practice test sections: 5 questions each, time per question same as the reported pace."""
    out = []
    for s in pattern["sections"]:
        obs = s["observed"]
        per_q = (obs["duration_minutes"] * 60 / obs["num_questions"]) if obs.get("num_questions") and obs.get("duration_minutes") else 72
        out.append({
            "name": s["name"],
            "category": s["category"],
            "topics": s["topics"],
            "num_questions": PRACTICE_QUESTIONS_PER_SECTION,
            "duration_seconds": max(60, int(round(per_q * PRACTICE_QUESTIONS_PER_SECTION / 10.0)) * 10),
        })
    return out


def source_observed(pattern: dict, s: dict) -> dict:
    """observed JSON for a pattern_sources row: section facts + the topics this page names."""
    section = next((x for x in pattern["sections"] if x["name"] == s["section"]), None)
    base = dict(section["observed"]) if section else {"test_name": pattern["test_name"]}
    return {**base, "documented_topics": list(s["topics"])}


def seed_patterns(db: Session) -> dict[str, int]:
    added = {"companies": 0, "pattern_sources": 0, "pattern_sources_updated": 0, "topic_maps_updated": 0,
             "templates": 0}
    for slug, pattern in PATTERNS.items():
        company = db.scalar(select(Company).where(Company.slug == slug))
        if company is None:
            info = NEW_COMPANIES[slug]
            company = Company(slug=slug, name=info["name"], description=info["description"],
                              official_careers_url=info["official_careers_url"])
            db.add(company)
            db.flush()
            added["companies"] += 1

        if (company.topic_map or {}).get("research_version") != RESEARCH_VERSION:
            company.topic_map = {
                "test_name": pattern["test_name"],
                "sources_note": "Topics compiled from publicly available sources (see the pattern sources list). "
                + pattern["pattern_notes"],
                "research_version": RESEARCH_VERSION,
                "sections": [
                    {"name": s["name"], "category": s["category"], "topics": s["topics"], "observed": s["observed"]}
                    for s in pattern["sections"]
                ],
            }
            company.pattern_notes = pattern["pattern_notes"]
            # Sirf official source confirm kare tab verified.
            company.pattern_verified = pattern["pattern_verified"] and any(
                s["confidence"] == "official" for s in pattern["sources"]
            )
            added["topic_maps_updated"] += 1

        existing = {(p.source_url, p.topic): p
                    for p in db.scalars(select(PatternSource).where(PatternSource.company_id == company.id))}
        for s in pattern["sources"]:
            observed = source_observed(pattern, s)
            row = existing.get((s["url"], s["topic"]))
            if row is not None:
                # Pehle se hai: sirf documented topics (aur unki date) refresh karo, baaki admin edits na chhedo.
                if (row.observed or {}).get("documented_topics") != observed["documented_topics"]:
                    row.observed = {**(row.observed or {}), "documented_topics": observed["documented_topics"]}
                    if s["topics"]:
                        row.date_accessed = TOPICS_ACCESSED
                    added["pattern_sources_updated"] += 1
                continue
            db.add(PatternSource(
                company_id=company.id, topic=s["topic"], section=s["section"], source_url=s["url"],
                source_title=s["title"], date_accessed=s["accessed"], summary=s["summary"], confidence=s["confidence"],
                observed=observed,
            ))
            added["pattern_sources"] += 1

        # Company ka practice test: researched sections + pace. Seeded template ko refresh karte hain.
        name = f"{company.name}-style Practice Test"
        template = db.scalar(select(AssessmentTemplate).where(AssessmentTemplate.name == name))
        sections = practice_sections(pattern)
        if template is None:
            db.add(AssessmentTemplate(
                name=name,
                description=f"Practice set following the publicly reported {pattern['test_name']} pattern "
                "(original questions, not past papers).",
                company_id=company.id, sections=sections, marks_correct=1.0,
                negative_marks=pattern["negative_marks"], pattern_verified=company.pattern_verified,
            ))
            added["templates"] += 1
        elif template.sections != sections:
            template.sections = sections
            template.negative_marks = pattern["negative_marks"]
            template.pattern_verified = company.pattern_verified
    db.flush()
    return added
