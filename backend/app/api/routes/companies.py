# ===== Yeh file kya karti hai =====
# Company routes: TCS/Infosys/Accenture jaisi companies ki info aur unke practice tests.

from datetime import date
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field, HttpUrl

from app.api.deps import AdminUser, CurrentUser
from app.api.deps import DB
from app.core.errors import AppError, not_found
from app.db.connection import Jsonb
from app.db.records import Record
from app.repositories.companies import COMPANY_COLUMNS, get_company_by_slug
from app.schemas.common import ORMModel
from app.schemas.questions import Category

router = APIRouter(prefix="/companies", tags=["companies"])


# Company ka response shape.
class CompanyOut(ORMModel):
    id: int
    slug: str
    name: str
    description: str | None
    official_careers_url: str | None
    pattern_notes: str | None
    pattern_verified: bool
    topic_map: dict | None = None


# Topic map ka shape: test ka naam + sections (har section me category + topics).
class TopicSection(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    category: Category
    topics: list[str] = Field(min_length=1, max_length=30)


class TopicMap(BaseModel):
    test_name: str = Field(min_length=1, max_length=120)
    sources_note: str = Field(min_length=1, max_length=1000)
    sections: list[TopicSection] = Field(min_length=1, max_length=12)


class PatternSourceOut(ORMModel):
    id: int
    topic: str | None
    section: str | None
    source_url: str
    source_title: str
    date_accessed: date
    summary: str
    confidence: str
    observed: dict | None


class PatternSourceIn(BaseModel):
    topic: str | None = Field(default=None, max_length=100)
    section: str | None = Field(default=None, max_length=120)
    source_url: HttpUrl
    source_title: str = Field(min_length=3, max_length=300)
    date_accessed: date
    # Pattern apne shabdon me - source ka question text yahan mat daalo.
    summary: str = Field(min_length=10, max_length=2000)
    confidence: Literal["official", "multiple_reports", "single_report"]
    observed: dict | None = None


class CompanyDetail(CompanyOut):
    pattern_sources: list[PatternSourceOut] = []
    question_count: int
    coding_problem_count: int
    templates: list[dict]
    topic_breakdown: list[dict]


# Nayi company banane ka input (admin).
class CompanyCreate(BaseModel):
    slug: str = Field(pattern=r"^[a-z0-9-]{2,60}$")
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    official_careers_url: HttpUrl | None = None
    pattern_notes: str | None = Field(default=None, max_length=4000)
    pattern_verified: bool = False
    topic_map: TopicMap | None = None


PATTERN_SOURCE_COLUMNS = "id, company_id, topic, section, source_url, source_title, date_accessed, summary, confidence, observed, created_at"


# Saari companies ki list.
@router.get("", response_model=list[CompanyOut])
def list_companies(db: DB, _: CurrentUser):
    return [Record(r) for r in db.fetch_all(f"SELECT {COMPANY_COLUMNS} FROM companies ORDER BY name")]


# Ek company ki detail: kitne questions, kaunse tests, topic breakdown.
@router.get("/{slug}", response_model=CompanyDetail)
def get_company(slug: str, db: DB, _: CurrentUser):
    company = get_company_by_slug(db, slug)
    if company is None:
        raise not_found("Company")
    params = {"company_id": company.id}
    # Visible questions of this company (hidden ones = reported 3+ times, waiting for an admin).
    q_count = db.fetch_value(
        "SELECT count(*) FROM questions WHERE company_id = %(company_id)s AND is_hidden = false", params
    ) or 0
    sources = [Record(r) for r in db.fetch_all(
        f"SELECT {PATTERN_SOURCE_COLUMNS} FROM pattern_sources WHERE company_id = %(company_id)s ORDER BY id", params
    )]
    c_count = db.fetch_value("SELECT count(*) FROM coding_problems WHERE company_id = %(company_id)s", params) or 0
    # (No ORDER BY here, exactly like the original query.)
    templates = [Record(r) for r in db.fetch_all(
        """
        SELECT id, name, pattern_verified FROM assessment_templates
        WHERE company_id = %(company_id)s AND is_active
        """,
        params,
    )]
    # GROUP BY: one row per category with how many questions it has (hidden ones included, as before).
    breakdown = [(r["category"], r["n"]) for r in db.fetch_all(
        """
        SELECT category, count(*) AS n
        FROM questions
        WHERE company_id = %(company_id)s
        GROUP BY category
        ORDER BY category
        """,
        params,
    )]
    out = CompanyOut.model_validate(company).model_dump()
    return CompanyDetail(
        **out,
        pattern_sources=[PatternSourceOut.model_validate(p) for p in sources],
        question_count=q_count,
        coding_problem_count=c_count,
        templates=[{"id": t.id, "name": t.name, "pattern_verified": t.pattern_verified} for t in templates],
        topic_breakdown=[{"category": c, "count": n} for c, n in breakdown],
    )


# Nayi company (admin).
@router.post("", response_model=CompanyOut, status_code=201)
def create_company(body: CompanyCreate, db: DB, _: AdminUser):
    if db.fetch_value("SELECT id FROM companies WHERE slug = %(slug)s", {"slug": body.slug}):
        raise AppError(409, "conflict", "Company slug already exists")
    data = body.model_dump()
    data["official_careers_url"] = str(body.official_careers_url) if body.official_careers_url else None
    data["topic_map"] = Jsonb(data["topic_map"])  # JSONB column (None is stored as JSON null, as before)
    row = db.fetch_one(
        f"""
        INSERT INTO companies (slug, name, description, official_careers_url, pattern_notes, pattern_verified, topic_map)
        VALUES (%(slug)s, %(name)s, %(description)s, %(official_careers_url)s, %(pattern_notes)s,
                %(pattern_verified)s, %(topic_map)s)
        RETURNING {COMPANY_COLUMNS}
        """,
        data,
    )
    db.commit()
    return Record(row)


# Company ka topic map badlo (admin) - naye topics add karo, purane hatao.
@router.put("/{slug}/topic-map", response_model=CompanyOut)
def update_topic_map(slug: str, body: TopicMap, db: DB, _: AdminUser):
    company = get_company_by_slug(db, slug)
    if company is None:
        raise not_found("Company")
    company.topic_map = body.model_dump()
    db.execute("UPDATE companies SET topic_map = %(topic_map)s WHERE id = %(id)s",
               {"topic_map": Jsonb(company.topic_map), "id": company.id})
    db.commit()
    return company


# Pattern evidence add karo (admin). pattern_verified sirf official source pe true hota hai.
@router.post("/{slug}/pattern-sources", response_model=PatternSourceOut, status_code=201)
def add_pattern_source(slug: str, body: PatternSourceIn, db: DB, _: AdminUser):
    company = get_company_by_slug(db, slug)
    if company is None:
        raise not_found("Company")
    data = body.model_dump()
    data["source_url"] = str(body.source_url)
    data["observed"] = Jsonb(data["observed"])
    data["company_id"] = company.id
    row = db.fetch_one(
        f"""
        INSERT INTO pattern_sources
            (company_id, topic, section, source_url, source_title, date_accessed, summary, confidence, observed)
        VALUES (%(company_id)s, %(topic)s, %(section)s, %(source_url)s, %(source_title)s, %(date_accessed)s,
                %(summary)s, %(confidence)s, %(observed)s)
        RETURNING {PATTERN_SOURCE_COLUMNS}
        """,
        data,
    )
    if body.confidence == "official" and body.topic is None:
        # An official whole-test source confirms the company's pattern.
        db.execute("UPDATE companies SET pattern_verified = true WHERE id = %(id)s", {"id": company.id})
    db.commit()
    return Record(row)
