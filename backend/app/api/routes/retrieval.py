# ===== Yeh file kya karti hai =====
# Search routes: question bank me smart search + search index rebuild (admin).

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import AdminUser, CurrentUser, ai_rate_limit
from app.api.deps import DB
from app.schemas.questions import Category, Difficulty, QuestionType
from app.services.search.retrieval import SearchFilters, get_retriever

router = APIRouter(prefix="/retrieval", tags=["retrieval"])


# Keyword + meaning (vector) search, filters ke saath.
@router.get("/search", dependencies=[Depends(ai_rate_limit)])
def search(
    db: DB,
    _: CurrentUser,
    q: Annotated[str, Query(min_length=2, max_length=500)],
    category: Annotated[list[Category] | None, Query()] = None,
    question_type: Annotated[list[QuestionType] | None, Query()] = None,
    difficulty: Difficulty | None = None,
    company: str | None = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
):
    company_id = (
        db.fetch_value("SELECT id FROM companies WHERE slug = %(slug)s", {"slug": company}) if company else None
    )
    return get_retriever().search(
        db,
        q,
        SearchFilters(categories=category, question_types=question_type, difficulty=difficulty, company_id=company_id),
        limit=limit,
    )


# Search index ki status (admin).
@router.get("/status")
def status(_: AdminUser):
    return get_retriever().status()


# Poora search index dobara banao (admin).
@router.post("/reindex")
def reindex(db: DB, _: AdminUser):
    return get_retriever().reindex_all(db)
