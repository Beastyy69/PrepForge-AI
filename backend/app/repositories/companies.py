# ===== Yeh file kya karti hai =====
# companies table ka SQL: id ya slug se company lao.

"""SQL for the companies table."""

from app.db.connection import Database
from app.db.records import Record

COMPANY_COLUMNS = (
    "id, slug, name, description, official_careers_url, pattern_notes, pattern_verified, topic_map, created_at"
)


def get_company(db: Database, company_id: int | None) -> Record | None:
    if not company_id:
        return None
    row = db.fetch_one(f"SELECT {COMPANY_COLUMNS} FROM companies WHERE id = %(id)s", {"id": company_id})
    return Record(row) if row else None


def get_company_by_slug(db: Database, slug: str) -> Record | None:
    row = db.fetch_one(f"SELECT {COMPANY_COLUMNS} FROM companies WHERE slug = %(slug)s", {"slug": slug})
    return Record(row) if row else None
